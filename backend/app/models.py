"""Database tables."""
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from .db import Base


def now() -> datetime:
    return datetime.now(timezone.utc)


class UTC(TypeDecorator):
    """Dates always come back with a time zone, also from SQLite."""
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value


def user_fk():
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)


def listing_fk():
    return mapped_column(ForeignKey("listings.id", ondelete="CASCADE"), index=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    token_version: Mapped[int] = mapped_column(default=0)
    phone: Mapped[str | None] = mapped_column(String(30))
    currency: Mapped[str] = mapped_column(String(3), default="BDT")
    location: Mapped[str] = mapped_column(String(60), default="Chattogram")
    language: Mapped[str] = mapped_column(String(5), default="en")
    duty_rate: Mapped[float] = mapped_column(default=20.0)
    email_alerts: Mapped[bool] = mapped_column(default=True)
    app_alerts: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(UTC, default=now)


class Listing(Base):
    """One product as sold by one store, with the price the store last showed."""
    __tablename__ = "listings"
    __table_args__ = (UniqueConstraint("store", "external_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    store: Mapped[str] = mapped_column(String(40), index=True)
    external_id: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(500))
    search_text: Mapped[str] = mapped_column(Text, default="")
    brand: Mapped[str | None] = mapped_column(String(80))
    category: Mapped[str] = mapped_column(String(40), default="Other", index=True)
    url: Mapped[str] = mapped_column(Text)
    image: Mapped[str | None] = mapped_column(Text)
    images: Mapped[list] = mapped_column(JSON, default=list)
    seller: Mapped[str | None] = mapped_column(String(120))
    topic: Mapped[str | None] = mapped_column(String(40))   # the shop category it came from
    price: Mapped[float]
    old_price: Mapped[float | None]
    currency: Mapped[str] = mapped_column(String(3))
    shipping: Mapped[float | None]              # None = the store does not tell us
    delivery_min: Mapped[int | None]            # days
    delivery_max: Mapped[int | None]
    in_stock: Mapped[bool | None]               # None = the store does not tell us
    rating: Mapped[float | None]
    reviews: Mapped[int | None]
    condition: Mapped[str] = mapped_column(String(20), default="New")
    international: Mapped[bool] = mapped_column(default=False)
    highlights: Mapped[list] = mapped_column(JSON, default=list)
    specs: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(UTC, default=now)
    last_checked: Mapped[datetime] = mapped_column(UTC, default=now, index=True)
    details_at: Mapped[datetime | None] = mapped_column(UTC)


class PricePoint(Base):
    """A price change we saw. Together these make the price history chart."""
    __tablename__ = "price_points"
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = listing_fk()
    price: Mapped[float]
    currency: Mapped[str] = mapped_column(String(3))
    at: Mapped[datetime] = mapped_column(UTC, default=now)


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (UniqueConstraint("user_id", "listing_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    listing_id: Mapped[int] = listing_fk()
    target_price: Mapped[float]                 # in the store's own currency
    start_price: Mapped[float]
    active: Mapped[bool] = mapped_column(default=True)
    was_in_stock: Mapped[bool] = mapped_column(default=True)
    notified_price: Mapped[float | None]
    notified_at: Mapped[datetime | None] = mapped_column(UTC)
    expiry_notified: Mapped[bool] = mapped_column(default=False)
    expires_at: Mapped[datetime] = mapped_column(UTC)
    created_at: Mapped[datetime] = mapped_column(UTC, default=now)
    listing: Mapped[Listing] = relationship()
    user: Mapped[User] = relationship()


class SavedItem(Base):
    __tablename__ = "saved_items"
    __table_args__ = (UniqueConstraint("user_id", "listing_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    listing_id: Mapped[int] = listing_fk()
    saved_price: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(UTC, default=now)
    listing: Mapped[Listing] = relationship()


class Comparison(Base):
    __tablename__ = "comparisons"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    name: Mapped[str] = mapped_column(String(120))
    listing_ids: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(UTC, default=now)


class Order(Base):
    """A purchase the user made at a store and recorded here."""
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(500))
    store: Mapped[str] = mapped_column(String(80))
    paid: Mapped[float]
    regular_price: Mapped[float | None]
    currency: Mapped[str] = mapped_column(String(3))
    created_at: Mapped[datetime] = mapped_column(UTC, default=now)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    read: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(UTC, default=now)


class Activity(Base):
    __tablename__ = "activity"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = user_fk()
    kind: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(UTC, default=now)


class Message(Base):
    """Feedback, 'notify me' and premium interest sent from the website."""
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    kind: Mapped[str] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(255))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTC, default=now)


class FxRate(Base):
    """The last exchange rates we received (1 USD = rate)."""
    __tablename__ = "fx_rates"
    currency: Mapped[str] = mapped_column(String(3), primary_key=True)
    rate: Mapped[float]
    updated_at: Mapped[datetime] = mapped_column(UTC)
