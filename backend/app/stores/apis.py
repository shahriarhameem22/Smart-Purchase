"""Stores reached through their official APIs. Each one switches on when its keys are set."""
import base64
import csv
import hashlib
import hmac
import io
import re
import time
from datetime import datetime, timezone
from html import unescape

from .. import cache
from ..config import get_settings
from .base import Item, Store, number, polite_get, request_json


def oauth_token(store: str, fetch) -> str:
    """Reuse an access token until shortly before it expires."""
    key = f"token:{store}"
    token = cache.get(key)
    if not token:
        data = fetch()
        token = data["access_token"]
        cache.put(key, token, max(60, int(data.get("expires_in", 3600)) - 120))
    return token


def days_until(date: str | None) -> int | None:
    if not date:
        return None
    try:
        then = datetime.fromisoformat(date.replace("Z", "+00:00"))
    except ValueError:
        return None
    return max(0, (then - datetime.now(timezone.utc)).days)


class Ebay(Store):
    id, name, site = "ebay", "eBay", "https://www.ebay.com"
    search_link = "https://www.ebay.com/sch/i.html?_nkw={q}"
    note = "Shipping to Bangladesh is shown when the seller gives it."
    setup = "Needs an approved eBay developer key (Browse API)."

    def ready(self):
        s = get_settings()
        return bool(s.ebay_client_id and s.ebay_client_secret)

    def _headers(self):
        s = get_settings()

        def fetch():
            basic = base64.b64encode(f"{s.ebay_client_id}:{s.ebay_client_secret}".encode()).decode()
            return request_json("POST", "https://api.ebay.com/identity/v1/oauth2/token",
                                headers={"Authorization": f"Basic {basic}"},
                                data={"grant_type": "client_credentials",
                                      "scope": "https://api.ebay.com/oauth/api_scope"})
        return {"Authorization": f"Bearer {oauth_token(self.id, fetch)}",
                "X-EBAY-C-MARKETPLACE-ID": s.ebay_marketplace,
                "X-EBAY-C-ENDUSERCTX": "contextualLocation=country%3DBD"}

    def _item(self, d, detailed=False) -> Item | None:
        price = d.get("price") or {}
        if not price.get("value"):
            return None
        ship = (d.get("shippingOptions") or [{}])[0]
        cost = ship.get("shippingCost") or {}
        seller = d.get("seller") or {}
        old = ((d.get("marketingPrice") or {}).get("originalPrice") or {}).get("value")
        stock = (d.get("estimatedAvailabilities") or [{}])[0].get("estimatedAvailabilityStatus")
        condition = d.get("condition") or "New"
        images = [i["imageUrl"] for i in [d.get("image") or {}, *(d.get("additionalImages") or [])] if i.get("imageUrl")]
        return Item(
            external_id=d["itemId"], name=d["title"], url=d["itemWebUrl"], price=float(price["value"]),
            currency=price["currency"], old_price=float(old) if old else None,
            image=images[0] if images else None, images=images[:6], brand=d.get("brand"),
            seller=seller.get("username"),
            shipping=float(cost["value"]) if cost.get("value") and cost.get("currency") == price["currency"] else None,
            delivery_min=days_until(ship.get("minEstimatedDeliveryDate")),
            delivery_max=days_until(ship.get("maxEstimatedDeliveryDate")),
            # search only returns items that can be bought now
            in_stock=stock != "OUT_OF_STOCK" if stock else True,
            condition="Refurbished" if "refurb" in condition.lower() else "New" if condition.lower().startswith("new") else "Used",
            specs=[[a["name"], a["value"]] for a in d.get("localizedAspects") or []][:60], detailed=detailed,
        )

    def search(self, query):
        data = request_json("GET", "https://api.ebay.com/buy/browse/v1/item_summary/search", headers=self._headers(),
                            params={"q": query, "limit": 50, "filter": "buyingOptions:{FIXED_PRICE},deliveryCountry:BD"})
        return [i for i in map(self._item, data.get("itemSummaries") or []) if i]

    def refresh(self, external_id, url, topic=None):
        return self._item(request_json("GET", f"https://api.ebay.com/buy/browse/v1/item/{external_id}",
                                       headers=self._headers()), True)


class AliExpress(Store):
    id, name, site = "aliexpress", "AliExpress", "https://www.aliexpress.com"
    search_link = "https://www.aliexpress.com/w/wholesale-{q}.html"
    note = "AliExpress's affiliate service does not give the shipping cost."
    setup = "Needs an approved AliExpress Affiliate API key."

    def ready(self):
        s = get_settings()
        return bool(s.aliexpress_app_key and s.aliexpress_app_secret)

    def _call(self, method: str, **params):
        s = get_settings()
        body = {"method": method, "app_key": s.aliexpress_app_key, "sign_method": "sha256",
                "timestamp": str(int(time.time() * 1000)), "target_currency": "USD", "target_language": "EN",
                "tracking_id": s.aliexpress_tracking_id, **params}
        body = {k: str(v) for k, v in body.items() if v not in ("", None)}
        text = "".join(k + body[k] for k in sorted(body))
        body["sign"] = hmac.new(s.aliexpress_app_secret.encode(), text.encode(), hashlib.sha256).hexdigest().upper()
        data = request_json("POST", "https://api-sg.aliexpress.com/sync", data=body)
        from .base import StoreError
        if "error_response" in data:
            raise StoreError("AliExpress refused the request. Check that the key is approved.")
        answer = next(iter(data.values()), {}).get("resp_result") or {}
        products = ((answer.get("result") or {}).get("products") or {}).get("product") or []
        return [i for i in map(self._item, products) if i]

    def _item(self, d):
        price = number(d.get("target_sale_price"))
        if not price:
            return None
        old = number(d.get("target_original_price"))
        rate = number(d.get("evaluate_rate"))
        days = number(d.get("ship_to_days"))
        photos = (d.get("product_small_image_urls") or {}).get("string") or []
        return Item(
            external_id=str(d["product_id"]), name=d["product_title"], price=price,
            url=d.get("promotion_link") or d["product_detail_url"], currency=d.get("target_sale_price_currency", "USD"),
            old_price=old if old and old > price else None, image=d.get("product_main_image_url"),
            images=[d.get("product_main_image_url"), *photos][:6], seller=d.get("shop_name"), in_stock=True,
            rating=round(rate / 20, 1) if rate else None,  # 95% positive -> 4.8 out of 5
            delivery_max=int(days) if days else None, detailed=True,
        )

    def search(self, query):
        return self._call("aliexpress.affiliate.product.query", keywords=query, page_no=1, page_size=50, ship_to_country="BD")

    def refresh(self, external_id, url, topic=None):
        return next(iter(self._call("aliexpress.affiliate.productdetail.get", product_ids=external_id, country="BD")), None)


class Amazon(Store):
    id, name, site = "amazon", "Amazon", "https://www.amazon.com"
    search_link = "https://www.amazon.com/s?k={q}"
    note = "Amazon's service does not give the shipping cost to Bangladesh."
    setup = "Needs Amazon's Creators API, which Amazon opens only after 10 qualifying affiliate sales in 30 days."
    RESOURCES = ["images.primary.large", "itemInfo.title", "itemInfo.byLineInfo", "itemInfo.features",
                 "offersV2.listings.price", "offersV2.listings.availability", "offersV2.listings.condition",
                 "offersV2.listings.merchantInfo"]

    def ready(self):
        s = get_settings()
        return bool(s.amazon_credential_id and s.amazon_credential_secret and s.amazon_partner_tag)

    def _call(self, operation: str, **body):
        s = get_settings()
        token = oauth_token(self.id, lambda: request_json("POST", s.amazon_token_url, json={
            "grant_type": "client_credentials", "client_id": s.amazon_credential_id,
            "client_secret": s.amazon_credential_secret, "scope": "creatorsapi::default"}))
        data = request_json("POST", f"https://creatorsapi.amazon/catalog/v1/{operation}",
                            headers={"Authorization": f"Bearer {token}", "x-marketplace": s.amazon_marketplace},
                            json={"partnerTag": s.amazon_partner_tag, "marketplace": s.amazon_marketplace,
                                  "resources": self.RESOURCES, **body})
        found = data.get("searchResult") or data.get("itemsResult") or {}
        return [i for i in map(self._item, found.get("items") or []) if i]

    def _item(self, d):
        offer = next(iter((d.get("offersV2") or {}).get("listings") or []), {})
        price = offer.get("price") or {}
        money = price.get("money") or {}
        if not money.get("amount"):
            return None
        info = d.get("itemInfo") or {}
        old = ((price.get("savingBasis") or {}).get("money") or {}).get("amount")
        status = (offer.get("availability") or {}).get("type", "")
        image = (((d.get("images") or {}).get("primary") or {}).get("large") or {}).get("url")
        return Item(
            external_id=d["asin"], name=info["title"]["displayValue"], url=d["detailPageURL"],
            price=float(money["amount"]), currency=money["currency"], old_price=float(old) if old else None, image=image,
            brand=((info.get("byLineInfo") or {}).get("brand") or {}).get("displayValue"),
            seller=(offer.get("merchantInfo") or {}).get("name"),
            in_stock=None if not status else "OUT" not in status.upper() and status.upper() != "UNAVAILABLE",
            highlights=((info.get("features") or {}).get("displayValues") or [])[:6], detailed=True,
        )

    def search(self, query):
        return self._call("searchItems", keywords=query)

    def refresh(self, external_id, url, topic=None):
        return next(iter(self._call("getItems", itemIds=[external_id])), None)


class Daraz(Store):
    """Daraz has no public product API and its robots.txt forbids automated search.
    The only permitted way in is a product feed that Daraz itself provides."""
    id, name, site = "daraz", "Daraz Bangladesh", "https://www.daraz.com.bd"
    country, international = "Bangladesh", False
    search_link = "https://www.daraz.com.bd/catalog/?q={q}"
    note = "Prices come from the feed Daraz provided. The shipping charge is not included."
    setup = "Daraz has no public product API and does not allow automated search of its website. It needs an official product feed from Daraz."

    def ready(self):
        return bool(get_settings().daraz_feed_url)

    def search(self, query):
        if cache.get("daraz:feed"):
            return []           # the feed was read recently and is already in our database
        import httpx
        from .base import StoreError
        try:
            response = httpx.get(get_settings().daraz_feed_url, timeout=60, follow_redirects=True)
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise StoreError("The Daraz product feed could not be read.") from error
        items = parse_feed(response.text)
        cache.put("daraz:feed", 1, 3600)
        return items


def parse_feed(text: str) -> list[Item]:
    """Reads a CSV or JSON product feed. Column names differ, so the common ones are accepted."""
    import json
    if text.lstrip()[:1] in "[{":
        rows = json.loads(text)
        rows = rows if isinstance(rows, list) else next((v for v in rows.values() if isinstance(v, list)), [])
    else:
        rows = list(csv.DictReader(io.StringIO(text)))
    items = []
    for row in rows:
        row = {re.sub(r"[^a-z]", "", str(k).lower()): v for k, v in row.items()}

        def pick(*names):
            return next((row[n] for n in names if row.get(n)), None)
        name, link = pick("name", "title", "productname"), pick("link", "url", "productlink", "producturl", "trackinglink")
        regular = number(pick("price", "regularprice", "originalprice"))
        price = number(pick("saleprice", "specialprice", "discountedprice", "currentprice")) or regular
        if not (name and link and price):
            continue
        stock = str(pick("availability", "stock", "stockstatus") or "").lower()
        items.append(Item(
            external_id=str(pick("id", "sku", "itemid", "productid") or link)[:255], name=name, url=link, price=price,
            currency=pick("currency") or "BDT", old_price=regular if regular and regular > price else None,
            image=pick("imagelink", "image", "imageurl", "picture"), brand=pick("brand"),
            seller=pick("seller", "sellername", "shopname"),
            in_stock=None if not stock else not (stock.startswith("out") or stock == "0"),
            rating=number(pick("rating")), reviews=int(number(pick("reviews", "reviewcount")) or 0) or None, detailed=True))
    return items


class WooCommerce(Store):
    """Any shop built with WooCommerce, through its public Store API."""
    note = "This shop's service does not give the shipping charge."

    def __init__(self, name: str, site: str):
        self.name, self.site = name, site.rstrip("/")
        self.id = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40]
        self.country, self.international = "Bangladesh", False
        self.search_link = self.site + "/?s={q}&post_type=product"

    def ready(self):
        return True

    def _get(self, path):
        from .base import StoreError
        response = polite_get(f"{self.site}/wp-json/wc/store/v1/products{path}")
        if response.status_code != 200:
            raise StoreError("This shop's product service is not answering.")
        return response.json()

    def _item(self, d):
        p = d["prices"]
        unit = 10 ** int(p.get("currency_minor_unit", 0))
        price, regular = float(p["price"] or 0) / unit, float(p.get("regular_price") or 0) / unit
        if not price:
            return None
        photos = [i["src"] for i in d.get("images") or []]
        brands = d.get("brands") or []
        return Item(
            external_id=str(d["id"]), name=unescape(d["name"]), url=d["permalink"], price=price,
            currency=p["currency_code"], old_price=regular if regular > price else None,
            image=photos[0] if photos else None, images=photos[:6], brand=brands[0]["name"] if brands else None,
            in_stock=d.get("is_in_stock"), rating=number(d.get("average_rating")) or None,
            reviews=d.get("review_count") or None, detailed=True)

    def search(self, query):
        from urllib.parse import quote_plus
        return [i for i in map(self._item, self._get(f"?search={quote_plus(query)}&per_page=50")) if i]

    def refresh(self, external_id, url, topic=None):
        return self._item(self._get(f"/{external_id}"))
