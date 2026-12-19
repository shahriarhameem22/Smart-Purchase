"""Search all stores, save what they answer, work out the total cost and rank the offers."""
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import cache, text
from .config import get_settings
from .fx import convert, get_rates
from .models import Listing, PricePoint, now
from .stores import Item, StoreError, all_stores
from .stores.shops import TOPICS

log = logging.getLogger(__name__)


# --- Saving -----------------------------------------------------------------

def save_items(db: Session, store_id: str, items: list[Item]) -> list[Listing]:
    """Add new products, update known ones, and note every price change."""
    items = list({i.external_id[:255]: i for i in items}.values())
    if not items:
        return []
    store = all_stores()[store_id]
    ids = [i.external_id[:255] for i in items]
    known = {x.external_id: x for x in db.scalars(
        select(Listing).where(Listing.store == store_id, Listing.external_id.in_(ids)))}
    saved = []
    for item in items:
        data = asdict(item)
        detailed = data.pop("detailed")
        data["external_id"] = item.external_id[:255]
        data["name"] = item.name[:500]
        data["seller"] = (item.seller or "")[:120] or None
        data["brand"] = text.guess_brand(item.name) or (item.brand or "").title()[:80] or None
        row = known.get(data["external_id"])
        if row is None:
            row = Listing(store=store_id, international=store.international, price=item.price, currency=item.currency)
            db.add(row)
            changed = True
        else:
            changed = row.price != item.price or row.currency != item.currency
        category = data.pop("category")
        row.category = category or row.category or text.guess_category(item.name)
        for key, value in data.items():
            # a short answer (from a list page) must not erase details we already have
            if value in (None, [], "") and key not in ("old_price", "shipping", "in_stock") and getattr(row, key):
                continue
            setattr(row, key, value)
        row.last_checked = now()
        if detailed:
            row.details_at = now()
        facts = " ".join([row.name, row.brand or "", row.category, " ".join(row.highlights or [])])
        kind = {"Mobile": "phone", "Laptop": "laptop"}.get(row.category, "")
        if row.topic in TOPICS and not (row.topic == "headphone" and row.category == "Other"):
            kind = TOPICS[row.topic][2]
        row.search_text = " ".join(dict.fromkeys(text.tokens(f"{facts} {kind}")))
        if changed:
            db.flush()
            db.add(PricePoint(listing_id=row.id, price=row.price, currency=row.currency))
        saved.append(row)
    try:
        db.commit()
    except IntegrityError:   # two visitors searched the same thing at once; the other one saved it
        db.rollback()
        return list(db.scalars(select(Listing).where(Listing.store == store_id, Listing.external_id.in_(ids))))
    return saved


def refresh_listing(db: Session, listing: Listing) -> bool:
    """Read one product's price again. Returns False if the store did not answer."""
    store = all_stores().get(listing.store)
    if not store or not store.ready():
        return False
    try:
        item = store.refresh(listing.external_id, listing.url, listing.topic)
    except StoreError as error:
        log.info("Could not refresh %s: %s", listing.id, error)
        return False
    if item is None:
        return False
    item.topic = item.topic or listing.topic
    item.external_id = listing.external_id
    save_items(db, listing.store, [item])
    return True


# --- Total cost -------------------------------------------------------------

def total_cost(listing: Listing, rates: dict, currency: str = "BDT", duty_rate: float | None = None) -> dict | None:
    """price + shipping + import duty, in the visitor's currency. None if we have no exchange rate."""
    duty_rate = get_settings().default_duty_rate if duty_rate is None else duty_rate
    price = convert(listing.price, listing.currency, currency, rates)
    if price is None:
        return None
    shipping = convert(listing.shipping, listing.currency, currency, rates)
    duty = round((price + (shipping or 0)) * duty_rate / 100, 2) if listing.international else 0.0
    return {"currency": currency, "price": price, "old_price": convert(listing.old_price, listing.currency, currency, rates),
            "shipping": shipping, "duty": duty, "duty_rate": duty_rate if listing.international else 0,
            "total": round(price + (shipping or 0) + duty, 2), "complete": shipping is not None}


def as_dict(listing: Listing, rates: dict, currency="BDT", duty_rate=None, full=False) -> dict:
    store = all_stores().get(listing.store)
    facts = " ".join([listing.name, *(listing.highlights or []), *(f"{a}: {b}" for a, b in (listing.specs or []))])
    data = {
        "id": listing.id, "name": listing.name, "brand": listing.brand, "category": listing.category,
        "image": listing.image, "url": listing.url, "seller": listing.seller,
        "store": {"id": listing.store, "name": store.name if store else listing.store.title(),
                  "international": listing.international, "note": store.note if store else ""},
        "price": listing.price, "currency": listing.currency, "in_stock": listing.in_stock,
        "delivery_min": listing.delivery_min, "delivery_max": listing.delivery_max,
        "rating": listing.rating, "reviews": listing.reviews, "condition": listing.condition,
        "highlights": listing.highlights or [], "features": text.features(facts), "storage": text.storage(facts),
        "last_checked": listing.last_checked.isoformat(), "cost": total_cost(listing, rates, currency, duty_rate),
    }
    if full:
        data |= {"images": listing.images or ([listing.image] if listing.image else []), "specs": listing.specs or []}
    return data


# --- Ranking ----------------------------------------------------------------

def rank(offers: list[dict], sort: str = "best") -> list[dict]:
    """Best overall deal = 70% total cost, 15% delivery time, 15% rating. Missing facts count as average."""
    priced = [o for o in offers if o["cost"]]
    unpriced = [o for o in offers if not o["cost"]]
    if not priced:
        return offers
    low = min(o["cost"]["total"] for o in priced)
    for offer in priced:
        days, rating = offer["delivery_max"], offer["rating"]
        score = 70 * low / offer["cost"]["total"]
        score += 15 * (1 - min(days, 30) / 30) if days is not None else 7.5
        score += 15 * rating / 5 if rating else 10.5
        score -= 100 if offer["in_stock"] is False else 20 if offer["in_stock"] is None else 0
        score -= 60 * offer.get("variant", 0)
        offer["score"] = round(score, 2)
    keys = {
        "best": lambda o: -o["score"],
        "cheapest": lambda o: (o["in_stock"] is False, o["cost"]["total"]),
        "fastest": lambda o: (o["in_stock"] is False, o["delivery_max"] if o["delivery_max"] is not None else 999, o["cost"]["total"]),
        "rating": lambda o: (-(o["rating"] or 0), o["cost"]["total"]),
    }
    return sorted(priced, key=keys.get(sort, keys["best"])) + unpriced


def add_groups(offers: list[dict]) -> None:
    """Give offers of the same product the same group number."""
    heads: list[dict] = []
    for offer in offers:
        head = next((h for h in heads if text.same_product(h["name"], offer["name"])), None)
        if head is None:
            heads.append(offer)
            head = offer
        offer["group"] = head["id"]


# --- Search -----------------------------------------------------------------

def store_prices(offers: list[dict], head: dict) -> list[dict]:
    """The same product at every store: the cheapest offer of each, lowest total first, available ones before others."""
    best: dict[str, dict] = {}
    for o in offers:
        if o.get("group") == head.get("group") and o["cost"]:
            key = (o["in_stock"] is not True, o["cost"]["total"])
            if o["store"]["id"] not in best or key < (best[o["store"]["id"]]["in_stock"] is not True, best[o["store"]["id"]]["cost"]["total"]):
                best[o["store"]["id"]] = o
    return sorted(best.values(), key=lambda o: (o["in_stock"] is not True, o["cost"]["total"]))


def ask_store(store, query: str) -> dict:
    """One store's live answer. Runs in its own thread, without touching the database."""
    state = {"id": store.id, "name": store.name, "note": store.note, "link": store.link(query), "international": store.international}
    if not store.ready():
        return state | {"status": "not_connected", "message": store.setup, "items": []}
    key = f"search:{store.id}:{query}"
    if cache.get(key):
        return state | {"status": "live", "message": "", "items": []}
    try:
        items = store.search(query)
        cache.put(key, 1, get_settings().search_cache_minutes * 60)
        return state | {"status": "live", "message": "", "items": items}
    except StoreError as error:
        return state | {"status": "error", "message": str(error), "items": []}
    except Exception:
        log.exception("Connector %s failed", store.id)
        return state | {"status": "error", "message": "This store sent an answer we could not read.", "items": []}


def search(db: Session, query: str, currency="BDT", duty_rate=None, limit=300) -> dict:
    parsed = text.parse_query(query)
    asked, store_query = parsed["words"], text.clean_query(query)
    stores = list(all_stores().values())
    if asked:
        with ThreadPoolExecutor(max_workers=8) as pool:
            states = list(pool.map(lambda s: ask_store(s, store_query), stores))
    else:
        states = [{"id": s.id, "name": s.name, "note": s.note, "link": s.link(""), "international": s.international, "items": [],
                   "status": "live" if s.ready() else "not_connected", "message": "" if s.ready() else s.setup} for s in stores]
    for state in states:
        save_items(db, state["id"], state.pop("items"))

    fx = get_rates(db)
    live = [s["id"] for s in states if s["status"] != "not_connected"]
    oldest = now() - timedelta(days=get_settings().max_listing_age_days)
    rows = []
    if asked:
        statement = select(Listing).where(Listing.store.in_(live), Listing.last_checked > oldest)
        for word in asked:   # quick first pass in the database; the exact check is below
            if word == "buds":
                statement = statement.where(or_(Listing.search_text.contains("buds"), Listing.search_text.contains("earbud")))
            elif len(word) <= 3 or word.isdigit():
                statement = statement.where(Listing.search_text.contains(word, autoescape=True))
            else:            # also find "ThinkPad" when the shop writes "Think Pad"
                glued = func.replace(func.replace(func.lower(Listing.name), " ", ""), "-", "")
                statement = statement.where(or_(Listing.search_text.contains(word, autoescape=True), glued.contains(word, autoescape=True)))
        rows = [r for r in db.scalars(statement.limit(5000)) if text.matches(asked, r.name, r.search_text)]
        if not any(text.ACCESSORY.search(w) for w in asked):
            rows = [r for r in rows if not text.ACCESSORY.search(r.name)]
    offers = []
    for row in rows:
        offer = as_dict(row, fx["rates"], currency, duty_rate)
        offer["variant"] = text.extra_variants(asked, row.name)
        in_bdt = total_cost(row, fx["rates"], "BDT", duty_rate)  # a budget typed in the search is in taka
        if parsed["max"] and (not in_bdt or in_bdt["total"] > parsed["max"]):
            continue
        if parsed["min"] and (not in_bdt or in_bdt["total"] < parsed["min"]):
            continue
        offers.append(offer)
    offers = rank(offers)
    found = len(offers)
    offers = offers[:limit]
    add_groups(offers)
    for state in states:
        state["count"] = sum(o["store"]["id"] == state["id"] for o in offers)
    return {"query": query, "words": asked, "budget": {"min": parsed["min"], "max": parsed["max"]}, "city": parsed["city"],
            "found": found, "results": offers, "stores": states, "currency": currency, "rates_updated": fx["updated_at"],
            "updated_at": max((o["last_checked"] for o in offers), default=None)}


def same_offers(db: Session, listing: Listing) -> list[Listing]:
    """The same product at other stores, from our own database."""
    oldest = now() - timedelta(days=get_settings().max_listing_age_days)
    ready = [s.id for s in all_stores().values() if s.ready()]
    statement = select(Listing).where(Listing.store != listing.store, Listing.store.in_(ready), Listing.last_checked > oldest,
                                      Listing.category == listing.category)
    if listing.brand:
        statement = statement.where(Listing.brand == listing.brand)
    best: dict[str, Listing] = {}        # the cheapest one at each store
    for x in db.scalars(statement.limit(5000)):
        if text.same_product(x.name, listing.name) and (x.store not in best or x.price < best[x.store].price):
            best[x.store] = x
    return list(best.values())


def trending(db: Session, rates: dict, currency="BDT", duty_rate=None, limit=8) -> list[dict]:
    """The biggest real discounts the stores show right now, at most two per category."""
    ready = [s.id for s in all_stores().values() if s.ready()]
    rows = db.scalars(select(Listing).where(
        Listing.store.in_(ready), Listing.old_price.is_not(None), Listing.old_price > Listing.price, Listing.image.is_not(None),
        or_(Listing.in_stock.is_(True), Listing.in_stock.is_(None)),
        Listing.last_checked > now() - timedelta(days=2)).limit(4000)).all()
    rows = sorted(rows, key=lambda r: 1 - r.price / r.old_price, reverse=True)
    picked, count = [], {}
    for row in rows:
        if count.get(row.category, 0) < max(1, limit // 4):
            count[row.category] = count.get(row.category, 0) + 1
            picked.append(row)
    picked += [r for r in rows if r not in picked]
    return [as_dict(r, rates, currency, duty_rate) for r in picked[:limit]]
