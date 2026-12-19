"""What every store connector has in common."""
import logging
import re
import threading
import time
from dataclasses import dataclass, field
from urllib.parse import quote_plus, urlsplit

import httpx

from .. import cache
from ..config import get_settings

log = logging.getLogger(__name__)
TIMEOUT = httpx.Timeout(20, connect=8)
BOT = "SmartPurchaseBot"


class StoreError(Exception):
    """A store could not answer. The text is shown to the visitor."""


@dataclass
class Item:
    """One product from one store, before it is saved."""
    external_id: str
    name: str
    url: str
    price: float
    currency: str
    old_price: float | None = None
    image: str | None = None
    images: list[str] = field(default_factory=list)
    brand: str | None = None
    category: str | None = None
    seller: str | None = None
    shipping: float | None = None
    delivery_min: int | None = None
    delivery_max: int | None = None
    in_stock: bool | None = None
    rating: float | None = None
    reviews: int | None = None
    condition: str = "New"
    highlights: list[str] = field(default_factory=list)
    specs: list = field(default_factory=list)
    topic: str | None = None      # the shop category it came from
    detailed: bool = False


class Store:
    id = ""
    name = ""
    country = "International"
    international = True
    site = ""
    search_link = ""          # {q} is replaced; opens the store's own search in the visitor's browser
    note = ""                 # what this store does not tell us
    setup = ""                # what is needed to switch it on

    def ready(self) -> bool:
        return False

    def link(self, query: str) -> str:
        return self.search_link.replace("{q}", quote_plus(query)) if query else self.site

    def search(self, query: str) -> list[Item]:
        raise NotImplementedError

    def refresh(self, external_id: str, url: str, topic: str | None = None) -> Item | None:
        """Read one product again. None means this store cannot do that."""
        return None


def number(value) -> float | None:
    """'16,000৳' -> 16000.0"""
    if value is None:
        return None
    match = re.search(r"\d[\d,]*(?:\.\d+)?", str(value))
    return float(match.group().replace(",", "")) if match else None


def request_json(method: str, url: str, **kwargs):
    """Call an official API and return its JSON, with a readable error."""
    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            response = client.request(method, url, **kwargs)
    except httpx.HTTPError as error:
        log.warning("%s failed: %s", url, type(error).__name__)
        raise StoreError("The store could not be reached. Please try again soon.") from error
    if response.status_code in (401, 403):
        log.warning("%s refused: %s %s", url, response.status_code, response.text[:300])
        raise StoreError("The store refused our API key. The key may be wrong or not approved yet.")
    if response.status_code == 429:
        raise StoreError("The store's request limit is used up for now.")
    if response.status_code >= 400:
        log.warning("%s answered %s: %s", url, response.status_code, response.text[:300])
        raise StoreError("The store's service had a problem. Please try again soon.")
    try:
        return response.json()
    except ValueError as error:
        raise StoreError("The store sent an answer we could not read.") from error


# --- Reading public web pages politely ---------------------------------------
# Rules: obey robots.txt, say who we are, one page per second, and stop for 30 minutes
# if the store says no. We never try to get around a block.

_host_locks: dict[str, threading.Lock] = {}
_last_call: dict[str, float] = {}
_guard = threading.Lock()


def user_agent() -> str:
    return f"{BOT}/1.0 (+{get_settings().frontend_url}/about)"


def parse_robots(text: str) -> list[tuple[bool, str]]:
    """Rules for our bot, or for * when our bot is not named. [(allowed, path)]"""
    groups: list[tuple[list[str], list]] = []
    agents: list[str] = []
    rules: list = []
    for line in text.splitlines():
        key, _, value = line.split("#")[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            if rules:
                agents, rules = [], []
            if not agents:
                groups.append((agents, rules))
            agents.append(value.lower())
        elif key in ("allow", "disallow") and agents:
            rules.append((key == "allow", value))
    ours = [r for a, r in groups if BOT.lower() in a] or [r for a, r in groups if "*" in a]
    return [rule for group in ours for rule in group if rule[1]]


def robots_allow(rules, path: str) -> bool:
    """The longest matching rule wins; 'allow' wins a tie (the robots.txt standard)."""
    best = (-1, True)
    for allowed, pattern in rules:
        regex = re.escape(pattern).replace(r"\*", ".*")
        regex = regex[:-2] + "$" if regex.endswith(r"\$") else regex
        if re.match(regex, path):
            best = max(best, (len(pattern), allowed))
    return best[1]


def _rules_for(client: httpx.Client, origin: str):
    key = f"robots:{origin}"
    rules = cache.get(key)
    if rules is None:
        response = client.get(origin + "/robots.txt")
        if response.status_code >= 500 or response.status_code in (401, 403, 429):
            raise StoreError("The store is not answering automated visits right now.")
        rules = parse_robots(response.text) if response.status_code == 200 else []
        cache.put(key, rules or [[True, "/"]], 24 * 3600)
    return rules


def polite_get(url: str) -> httpx.Response:
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    if cache.get(f"pause:{origin}"):
        raise StoreError("The store asked us to slow down, so we are waiting before trying again.")
    with _guard:
        lock = _host_locks.setdefault(origin, threading.Lock())
    with lock:
        try:
            with httpx.Client(timeout=TIMEOUT, follow_redirects=True,
                              headers={"User-Agent": user_agent()}) as client:
                path = parts.path + (f"?{parts.query}" if parts.query else "")
                if not robots_allow(_rules_for(client, origin), path):
                    raise StoreError("The store does not allow automated access to this page.")
                wait = 1 - (time.monotonic() - _last_call.get(origin, -9))
                if wait > 0:
                    time.sleep(wait)
                response = client.get(url)
                _last_call[origin] = time.monotonic()
        except httpx.HTTPError as error:
            log.warning("%s failed: %s", url, type(error).__name__)
            raise StoreError("The store could not be reached. Please try again soon.") from error
    if response.status_code in (401, 403, 429, 503):
        log.warning("%s answered %s, pausing 30 minutes", url, response.status_code)
        cache.put(f"pause:{origin}", 1, 1800)
        raise StoreError("The store is not answering automated visits right now.")
    return response
