"""Background work: refresh prices, then check every alert."""
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import cache
from .catalog import refresh_listing, save_items
from .config import get_settings
from .db import SessionLocal
from .fx import get_rates
from .mailer import send_email
from .models import Activity, Alert, Listing, Notification, SavedItem, now
from .stores import CategoryShop, StoreError, all_stores

log = logging.getLogger(__name__)
PAGES_PER_RUN = 24          # pages read from each shop in one run, one per second


def money(amount: float, currency: str) -> str:
    return f"{'৳' if currency == 'BDT' else currency + ' '}{amount:,.0f}" if amount >= 100 else f"{currency} {amount:,.2f}"


def update_watched(db: Session) -> int:
    """Products with an alert or saved by someone are read again, longest-waiting first."""
    alerts = select(Alert.listing_id).where(Alert.active, Alert.expires_at > now())
    saved = select(SavedItem.listing_id)
    rows = db.scalars(select(Listing).where(or_(Listing.id.in_(alerts), Listing.id.in_(saved)),
                                            Listing.last_checked < now() - timedelta(minutes=20))
                      .order_by(Listing.id.in_(saved), Listing.last_checked).limit(150)).all()
    return sum(refresh_listing(db, row) for row in rows)


def read_shop(store) -> tuple[str, list]:
    """Read the next pages of one shop, remembering where we stopped. Runs in its own thread."""
    topics, pages = list(store.pages), []
    place = cache.get(f"place:{store.id}") or {"topic": 0, "page": 1}
    for _ in range(min(PAGES_PER_RUN, len(topics) * 8)):
        topic = topics[place["topic"] % len(topics)]
        try:
            items = store.read(topic, place["page"])
        except StoreError as error:
            log.warning("%s update stopped: %s", store.name, error)
            break
        except Exception:
            log.exception("%s: could not read %s", store.name, topic)
            items = []
        pages += items
        if not store.can_page or len(items) < 15 or place["page"] >= 8:
            place = {"topic": (place["topic"] + 1) % len(topics), "page": 1}
        else:
            place["page"] += 1
        cache.put(f"place:{store.id}", place, 7 * 86400)
        if not store.can_page and place["topic"] == 0:
            break                         # every page of this shop is done
    return store.id, pages


def update_shops(db: Session) -> dict[str, int]:
    shops = [s for s in all_stores().values() if isinstance(s, CategoryShop) and s.ready()]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(read_shop, shops))
    return {store_id: len(save_items(db, store_id, items)) for store_id, items in results}


def notify(db: Session, alert: Alert, title: str, body: str) -> None:
    user = alert.user
    if user.app_alerts:
        db.add(Notification(user_id=user.id, listing_id=alert.listing_id, title=title, body=body))
    db.add(Activity(user_id=user.id, kind="alert", text=f"{title}: {alert.listing.name}"[:300]))
    if user.email_alerts:
        send_email(user.email, user.name, title, body, f"{get_settings().frontend_url}/product/{alert.listing_id}")


def check_alerts(db: Session) -> int:
    sent = 0
    for alert in db.scalars(select(Alert).where(Alert.active)).all():
        item = alert.listing
        price = money(item.price, item.currency)
        if alert.expires_at <= now():
            if not alert.expiry_notified:
                alert.expiry_notified = True
                notify(db, alert, "Price alert expired", f"Your alert for {item.name} has ended. You can renew it any time.")
                sent += 1
        else:
            back = item.in_stock is True and not alert.was_in_stock
            if item.in_stock is not None:
                alert.was_in_stock = item.in_stock
            reached = item.in_stock is not False and item.price <= alert.target_price
            if reached and (alert.notified_price is None or item.price < alert.notified_price):
                alert.notified_price, alert.notified_at = item.price, now()
                notify(db, alert, "Price dropped",
                       f"{item.name} is now {price}, at or below your target of {money(alert.target_price, item.currency)}.")
                sent += 1
            elif back:
                alert.notified_at = now()
                notify(db, alert, "Back in stock", f"{item.name} is in stock again at {price}.")
                sent += 1
            if item.price > alert.target_price:
                alert.notified_price = None      # went up again, so the next drop is news
        db.commit()
    return sent


def run_all() -> dict:
    """One full round. Only one can run at a time, also with several servers."""
    if not cache.acquire("jobs:lock", 1500):
        return {"skipped": "already running"}
    try:
        with SessionLocal() as db:
            get_rates(db)
            result = {"watched": update_watched(db), "shops": update_shops(db), "alerts_sent": check_alerts(db)}
        cache.put("jobs:last", {"at": now().isoformat(), **result}, 7 * 86400)
        log.info("Update finished: %s", result)
        return result
    finally:
        cache.delete("jobs:lock")
