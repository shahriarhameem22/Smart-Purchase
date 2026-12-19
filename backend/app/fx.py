"""Live exchange rates from open.er-api.com (free, updated daily, no key)."""
import logging
from datetime import datetime, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import cache
from .models import FxRate

log = logging.getLogger(__name__)
URL = "https://open.er-api.com/v6/latest/USD"
CURRENCIES = {"BDT": "৳", "USD": "$", "EUR": "€", "GBP": "£", "INR": "₹", "AED": "AED", "SAR": "SAR", "CNY": "¥",
              "JPY": "¥", "CAD": "C$", "AUD": "A$", "SGD": "S$", "MYR": "RM", "PKR": "Rs"}


def get_rates(db: Session) -> dict:
    """{'rates': {...}, 'updated_at': iso, 'fresh': bool}. Rates are empty if none were ever received."""
    data = cache.get("fx")
    if data:
        return data
    try:
        answer = httpx.get(URL, timeout=10).json()
        if answer.get("result") != "success":
            raise ValueError("bad answer")
        updated = datetime.fromtimestamp(answer["time_last_update_unix"], timezone.utc)
        rates = {c: float(answer["rates"][c]) for c in CURRENCIES if c in answer["rates"]}
        for code, rate in rates.items():
            db.merge(FxRate(currency=code, rate=rate, updated_at=updated))
        db.commit()
        data = {"rates": rates, "updated_at": updated.isoformat(), "fresh": True}
        cache.put("fx", data, 6 * 3600)
        return data
    except (httpx.HTTPError, ValueError, KeyError) as error:
        log.warning("Exchange rates unavailable: %s", type(error).__name__)
        db.rollback()
    rows = db.scalars(select(FxRate)).all()      # the last rates we did receive
    data = {"rates": {r.currency: r.rate for r in rows},
            "updated_at": max(r.updated_at for r in rows).isoformat() if rows else None, "fresh": False}
    cache.put("fx", data, 300)
    return data


def convert(amount: float | None, source: str, target: str, rates: dict) -> float | None:
    if amount is None:
        return None
    if source == target:
        return round(amount, 2)
    if source not in rates or target not in rates:
        return None
    return round(amount / rates[source] * rates[target], 2)
