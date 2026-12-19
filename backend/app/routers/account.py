"""Accounts and everything that belongs to one user."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from .. import catalog, fx
from ..db import get_db
from ..models import (Activity, Alert, Comparison, Listing, Notification, Order, PricePoint, SavedItem, User, now)
from ..security import check_password, current_user, hasher, make_token, rate_limit
from ..stores import all_stores
from .public import money_choice

router = APIRouter()
DUMMY_HASH = hasher.hash("so-that-unknown-emails-take-as-long-as-known-ones")


def log_activity(db: Session, user: User, kind: str, text: str):
    db.add(Activity(user_id=user.id, kind=kind, text=text[:300]))


def get_listing(db: Session, listing_id: int) -> Listing:
    listing = db.get(Listing, listing_id)
    if not listing:
        raise HTTPException(404, "We could not find that product.")
    return listing


def own(db: Session, model, item_id: int, user: User):
    item = db.get(model, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "We could not find that.")
    return item


# --- Account ----------------------------------------------------------------

class SignupIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


def me_dict(user: User) -> dict:
    return {k: getattr(user, k) for k in ("id", "name", "email", "phone", "currency", "location", "language", "duty_rate",
                                          "email_alerts", "app_alerts")}


@router.post("/auth/signup", status_code=201, dependencies=[rate_limit("auth", 10)])
def signup(data: SignupIn, db: Session = Depends(get_db)):
    user = User(name=data.name.strip(), email=data.email.lower(), password_hash=hasher.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists. Try logging in.")
    return {"token": make_token(user), "user": me_dict(user)}


@router.post("/auth/login", dependencies=[rate_limit("auth", 10)])
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if not check_password(user.password_hash if user else DUMMY_HASH, data.password) or not user:
        raise HTTPException(401, "The email or password is not correct.")
    return {"token": make_token(user), "user": me_dict(user)}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return me_dict(user)


class MeIn(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=80)
    phone: str | None = Field(None, max_length=30)
    currency: str | None = None
    location: str | None = Field(None, max_length=60)
    language: Literal["en", "bn"] | None = None
    duty_rate: float | None = Field(None, ge=0, le=300)
    email_alerts: bool | None = None
    app_alerts: bool | None = None


@router.patch("/me")
def update_me(data: MeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if data.currency and data.currency not in fx.CURRENCIES:
        raise HTTPException(422, "We do not support that currency.")
    for key, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(user, key, value)
    db.commit()
    return me_dict(user)


class PasswordIn(BaseModel):
    current: str = Field(max_length=128)
    new: str = Field(min_length=8, max_length=128)


@router.post("/me/password", dependencies=[rate_limit("auth", 10)])
def change_password(data: PasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not check_password(user.password_hash, data.current):
        raise HTTPException(400, "Your current password is not correct.")
    user.password_hash = hasher.hash(data.new)
    user.token_version += 1           # logs out every other device
    db.commit()
    return {"token": make_token(user)}


class DeleteIn(BaseModel):
    password: str = Field(max_length=128)


@router.post("/me/delete", dependencies=[rate_limit("auth", 10)])
def delete_me(data: DeleteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not check_password(user.password_hash, data.password):
        raise HTTPException(400, "The password is not correct.")
    for model in (Alert, SavedItem, Comparison, Order, Notification, Activity):
        db.execute(delete(model).where(model.user_id == user.id))
    db.delete(user)
    db.commit()
    return {"ok": True}


@router.get("/me/summary")
def summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    def count(model, *extra):
        return db.scalar(select(func.count()).select_from(model).where(model.user_id == user.id, *extra))
    rates = fx.get_rates(db)["rates"]
    saved_money = 0.0
    for order in db.scalars(select(Order).where(Order.user_id == user.id)):
        if order.regular_price and order.regular_price > order.paid:
            saved_money += fx.convert(order.regular_price - order.paid, order.currency, user.currency, rates) or 0
    activity = db.scalars(select(Activity).where(Activity.user_id == user.id).order_by(Activity.id.desc()).limit(20)).all()
    return {"saved": count(SavedItem), "alerts": count(Alert, Alert.active, Alert.expires_at > now()), "comparisons": count(Comparison),
            "orders": count(Order), "money_saved": round(saved_money, 2), "currency": user.currency,
            "activity": [{"kind": a.kind, "text": a.text, "at": a.created_at.isoformat()} for a in activity]}


# --- Saved products ---------------------------------------------------------

class ListingIn(BaseModel):
    listing_id: int


@router.get("/saved")
def saved(choice=Depends(money_choice), user: User = Depends(current_user), db: Session = Depends(get_db)):
    rates = fx.get_rates(db)["rates"]
    rows = db.scalars(select(SavedItem).options(joinedload(SavedItem.listing)).where(SavedItem.user_id == user.id)
                      .order_by(SavedItem.id.desc())).all()
    return [{"id": s.id, "at": s.created_at.isoformat(), "dropped": s.listing.price < s.saved_price,
             "listing": catalog.as_dict(s.listing, rates, *choice)} for s in rows]


@router.post("/saved", status_code=201)
def save(data: ListingIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    listing = get_listing(db, data.listing_id)
    if not db.scalar(select(SavedItem).where(SavedItem.user_id == user.id, SavedItem.listing_id == listing.id)):
        db.add(SavedItem(user_id=user.id, listing_id=listing.id, saved_price=listing.price))
        log_activity(db, user, "saved", f"Saved new item: {listing.name}")
        db.commit()
    return {"ok": True}


@router.delete("/saved/{listing_id}")
def unsave(listing_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(delete(SavedItem).where(SavedItem.user_id == user.id, SavedItem.listing_id == listing_id))
    db.commit()
    return {"ok": True}


# --- Price alerts -----------------------------------------------------------

class AlertIn(BaseModel):
    listing_id: int
    target_price: float = Field(gt=0, le=1e9)       # in the store's currency
    days: int = Field(90, ge=1, le=365)


class AlertEdit(BaseModel):
    active: bool | None = None
    target_price: float | None = Field(None, gt=0, le=1e9)
    days: int | None = Field(None, ge=1, le=365)


def alert_dict(alert: Alert, history: list, rates, choice) -> dict:
    item = alert.listing
    change = round((item.price / alert.start_price - 1) * 100, 1) if alert.start_price else 0
    status = ("expired" if alert.expires_at <= now() else "out_of_stock" if item.in_stock is False
              else "dropped" if change < 0 else "increased" if change > 0 else "watching")
    return {"id": alert.id, "active": alert.active, "status": status, "change": change, "target_price": alert.target_price,
            "start_price": alert.start_price, "currency": item.currency, "reached": item.price <= alert.target_price,
            "target": fx.convert(alert.target_price, item.currency, choice[0], rates),
            "start": fx.convert(alert.start_price, item.currency, choice[0], rates),
            "notified_at": alert.notified_at and alert.notified_at.isoformat(), "created_at": alert.created_at.isoformat(),
            "expires_at": alert.expires_at.isoformat(), "history": history, "listing": catalog.as_dict(item, rates, *choice)}


@router.get("/alerts")
def alerts(choice=Depends(money_choice), user: User = Depends(current_user), db: Session = Depends(get_db)):
    rates = fx.get_rates(db)["rates"]
    rows = db.scalars(select(Alert).options(joinedload(Alert.listing)).where(Alert.user_id == user.id).order_by(Alert.id.desc())).all()
    history: dict[int, list] = {}
    for p in db.scalars(select(PricePoint).where(PricePoint.listing_id.in_([a.listing_id for a in rows])).order_by(PricePoint.at)):
        history.setdefault(p.listing_id, []).append({"at": p.at.isoformat(), "price": p.price})
    return [alert_dict(a, history.get(a.listing_id, [])[-30:], rates, choice) for a in rows]


@router.post("/alerts", status_code=201)
def create_alert(data: AlertIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    listing = get_listing(db, data.listing_id)
    alert = db.scalar(select(Alert).where(Alert.user_id == user.id, Alert.listing_id == listing.id))
    if not alert:
        if db.scalar(select(func.count()).select_from(Alert).where(Alert.user_id == user.id)) >= 50:
            raise HTTPException(400, "You can have up to 50 alerts. Delete one first.")
        alert = Alert(user_id=user.id, listing_id=listing.id, start_price=listing.price, was_in_stock=listing.in_stock is not False)
        db.add(alert)
    alert.target_price, alert.active = data.target_price, True
    alert.expires_at, alert.expiry_notified, alert.notified_price = now() + timedelta(days=data.days), False, None
    log_activity(db, user, "alert", f"Alert created for {listing.name}")
    db.commit()
    return {"id": alert.id}


@router.patch("/alerts/{alert_id}")
def edit_alert(alert_id: int, data: AlertEdit, user: User = Depends(current_user), db: Session = Depends(get_db)):
    alert = own(db, Alert, alert_id, user)
    if data.active is not None:
        alert.active = data.active
    if data.target_price:
        alert.target_price, alert.notified_price = data.target_price, None
    if data.days:                     # renew
        alert.expires_at, alert.expiry_notified, alert.active = now() + timedelta(days=data.days), False, True
        alert.start_price, alert.notified_price = alert.listing.price, None
    db.commit()
    return {"ok": True}


@router.delete("/alerts/{alert_id}")
def delete_alert(alert_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(own(db, Alert, alert_id, user))
    db.commit()
    return {"ok": True}


# --- Comparisons ------------------------------------------------------------

class ComparisonIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    listing_ids: list[int] = Field(min_length=2, max_length=4)


@router.get("/comparisons")
def comparisons(choice=Depends(money_choice), user: User = Depends(current_user), db: Session = Depends(get_db)):
    rates = fx.get_rates(db)["rates"]
    rows = db.scalars(select(Comparison).where(Comparison.user_id == user.id).order_by(Comparison.id.desc())).all()
    listings = {x.id: x for x in db.scalars(select(Listing).where(Listing.id.in_({i for c in rows for i in c.listing_ids})))}
    return [{"id": c.id, "name": c.name, "at": c.created_at.isoformat(),
             "items": [catalog.as_dict(listings[i], rates, *choice) for i in c.listing_ids if i in listings]} for c in rows]


@router.post("/comparisons", status_code=201)
def save_comparison(data: ComparisonIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for listing_id in data.listing_ids:
        get_listing(db, listing_id)
    item = Comparison(user_id=user.id, name=data.name, listing_ids=list(dict.fromkeys(data.listing_ids)))
    db.add(item)
    log_activity(db, user, "compare", f"Compared {len(item.listing_ids)} products: {data.name}")
    db.commit()
    return {"id": item.id}


@router.delete("/comparisons/{item_id}")
def delete_comparison(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(own(db, Comparison, item_id, user))
    db.commit()
    return {"ok": True}


# --- Orders (a personal record; SmartPurchase itself does not sell) -----------

class OrderIn(BaseModel):
    listing_id: int
    paid: float = Field(gt=0, le=1e9)               # in the store's currency


@router.get("/orders")
def orders(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc())).all()
    return [{"id": o.id, "listing_id": o.listing_id, "name": o.name, "store": o.store, "paid": o.paid, "regular_price": o.regular_price,
             "currency": o.currency, "at": o.created_at.isoformat()} for o in rows]


@router.post("/orders", status_code=201)
def add_order(data: OrderIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    listing = get_listing(db, data.listing_id)
    store = all_stores().get(listing.store)
    order = Order(user_id=user.id, listing_id=listing.id, name=listing.name, store=store.name if store else listing.store,
                  paid=data.paid, regular_price=listing.old_price or listing.price, currency=listing.currency)
    db.add(order)
    log_activity(db, user, "order", f"Recorded a purchase: {listing.name}")
    db.commit()
    return {"id": order.id}


@router.delete("/orders/{item_id}")
def delete_order(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(own(db, Order, item_id, user))
    db.commit()
    return {"ok": True}


# --- Notifications ----------------------------------------------------------

@router.get("/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    mine = Notification.user_id == user.id
    rows = db.scalars(select(Notification).where(mine).order_by(Notification.id.desc()).limit(30)).all()
    return {"unread": db.scalar(select(func.count()).select_from(Notification).where(mine, Notification.read.is_(False))),
            "items": [{"id": n.id, "title": n.title, "body": n.body, "read": n.read, "listing_id": n.listing_id,
                       "at": n.created_at.isoformat()} for n in rows]}


@router.post("/notifications/read")
def mark_read(user: User = Depends(current_user), db: Session = Depends(get_db)):
    for n in db.scalars(select(Notification).where(Notification.user_id == user.id, Notification.read.is_(False))):
        n.read = True
    db.commit()
    return {"ok": True}
