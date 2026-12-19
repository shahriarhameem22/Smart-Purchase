"""Everything a visitor can use without an account."""
import secrets
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, text as sql
from sqlalchemy.orm import Session

from .. import cache, catalog, chat, fx
from ..config import get_settings
from ..db import get_db
from ..jobs import run_all
from ..mailer import email_ready
from ..models import Listing, Message, PricePoint, User, now
from ..security import optional_user, rate_limit
from ..stores import PLANNED, all_stores

router = APIRouter()
Duty = Query(None, ge=0, le=300)


def money_choice(currency: str = "BDT", duty: float | None = Duty, user: User | None = Depends(optional_user)):
    """The visitor's currency and duty rate."""
    currency = currency.upper()
    if currency not in fx.CURRENCIES:
        raise HTTPException(422, "We do not support that currency.")
    return currency, duty if duty is not None else user.duty_rate if user else None


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(sql("select 1"))
    return {"ok": True, "redis": cache.ping()}


@router.get("/search", dependencies=[rate_limit("search", 30)])
def search(q: str = Query(min_length=2, max_length=200), choice=Depends(money_choice), db: Session = Depends(get_db)):
    return catalog.search(db, q, *choice)


@router.get("/trending")
def trending(limit: int = Query(8, ge=1, le=40), choice=Depends(money_choice), db: Session = Depends(get_db)):
    return catalog.trending(db, fx.get_rates(db)["rates"], *choice, limit)


@router.get("/listings")
def several(ids: str = Query(max_length=200), choice=Depends(money_choice), db: Session = Depends(get_db)):
    """Products by number, for a saved comparison:  /listings?ids=4,8,15"""
    wanted = [int(i) for i in ids.split(",") if i.strip().isdigit()][:10]
    rows = {x.id: x for x in db.scalars(select(Listing).where(Listing.id.in_(wanted)))}
    rates = fx.get_rates(db)["rates"]
    return catalog.rank([catalog.as_dict(rows[i], rates, *choice) for i in wanted if i in rows])


@router.get("/listings/{listing_id}", dependencies=[rate_limit("listing", 60)])
def product(listing_id: int, choice=Depends(money_choice), db: Session = Depends(get_db)):
    listing = db.get(Listing, listing_id)
    if not listing:
        raise HTTPException(404, "We could not find that product.")
    live = True
    old = now() - timedelta(hours=1)
    if listing.details_at is None or listing.last_checked < old:
        live = catalog.refresh_listing(db, listing) or listing.last_checked >= old
    rates = fx.get_rates(db)["rates"]
    points = db.scalars(select(PricePoint).where(PricePoint.listing_id == listing_id).order_by(PricePoint.at)).all()
    others = catalog.rank([catalog.as_dict(x, rates, *choice) for x in catalog.same_offers(db, listing)])
    history = [{"at": p.at.isoformat(), "price": fx.convert(p.price, p.currency, choice[0], rates)} for p in points[-200:]]
    return catalog.as_dict(listing, rates, *choice, full=True) | {
        "live": live, "history": [h for h in history if h["price"] is not None], "others": others,
        "search_links": [{"name": s.name, "link": s.link(listing.name)} for s in all_stores().values() if not s.ready()]}


@router.get("/rates")
def rates(db: Session = Depends(get_db)):
    return fx.get_rates(db) | {"symbols": fx.CURRENCIES, "duty_rate": get_settings().default_duty_rate}


@router.get("/stores")
def stores():
    listed = [{"id": s.id, "name": s.name, "country": s.country, "site": s.site, "status": "live" if s.ready() else "not_connected",
               "message": s.note if s.ready() else s.setup} for s in all_stores().values()]
    return listed + [p | {"status": "planned", "message": "Planned for a later version."} for p in PLANNED]


@router.get("/status")
def status():
    return {"email": email_ready(), "last_update": cache.get("jobs:last")}


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    last_ids: list[int] = Field(default=[], max_length=10)
    currency: str = "BDT"


@router.post("/chat", dependencies=[rate_limit("chat", 20)])
def talk(data: ChatIn, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    currency = data.currency if data.currency in fx.CURRENCIES else "BDT"
    return chat.answer(db, data.message, data.last_ids, user, currency)


class MessageIn(BaseModel):
    kind: Literal["feedback", "store", "premium"]
    text: str = Field(min_length=2, max_length=2000)
    email: EmailStr | None = None


@router.post("/messages", status_code=201, dependencies=[rate_limit("message", 5)])
def send_message(data: MessageIn, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    db.add(Message(user_id=user.id if user else None, kind=data.kind, text=data.text, email=data.email or (user.email if user else None)))
    db.commit()
    return {"ok": True}


@router.post("/internal/update", status_code=202, include_in_schema=False)
def start_update(tasks: BackgroundTasks, x_cron_secret: str = Header("")):
    """Called on a timer by GitHub Actions on the free plan, where a separate worker is not available."""
    secret = get_settings().cron_secret
    if not secret or not secrets.compare_digest(secret.encode(), x_cron_secret.encode()):
        raise HTTPException(403, "Wrong or missing secret.")
    tasks.add_task(run_all)
    return {"started": True}
