"""Bangladeshi shops whose robots.txt allows automated visits to their category pages.

None of them has a public product API. We never use their search pages. Instead we pick the category
that fits the question, read that page, and search inside our own copy.
To add a shop: check its robots.txt, then add a class at the bottom with its category addresses.
"""
import re
from urllib.parse import urljoin, urlsplit

from selectolax.parser import HTMLParser

from .. import cache
from ..config import get_settings
from ..text import words
from .base import Item, Store, StoreError, number, polite_get

# topic -> (our category, search words that lead to it, word added to its products so a search finds them)
TOPICS = {
    "phone": ("Mobile", "phone", "phone"),
    "iphone": ("Mobile", "iphone", "phone"),
    "samsung": ("Mobile", "galaxy", "phone"),
    "google": ("Mobile", "pixel", "phone"),
    "xiaomi": ("Mobile", "poco", "phone"),
    "realme": ("Mobile", "", "phone"), "oneplus": ("Mobile", "nord", "phone"), "vivo": ("Mobile", "", "phone"),
    "oppo": ("Mobile", "", "phone"), "honor": ("Mobile", "", "phone"), "infinix": ("Mobile", "", "phone"),
    "tecno": ("Mobile", "", "phone"),
    "laptop": ("Laptop", "laptop vivobook ideapad thinkpad zenbook", "laptop"),
    "macbook": ("Laptop", "macbook", "laptop"),
    "gaming-laptop": ("Laptop", "", "laptop"),
    "earbuds": ("Headphones", "earbud buds", "earbud"),
    "airpods": ("Headphones", "airpod", "earbud"),
    "earphone": ("Headphones", "earphone", "earphone"),
    "neckband": ("Headphones", "neckband", "neckband"),
    "headphone": ("Headphones", "headphone", "headphone"),
    "bluetooth-headphone": ("Headphones", "headphone", "headphone"),
    "mouse": ("Other", "mouse", "mouse"), "gaming-mouse": ("Gaming", "", "mouse"),
    "keyboard": ("Other", "keyboard", "keyboard"), "gaming-keyboard": ("Gaming", "", "keyboard"),
    "gaming": ("Gaming", "gaming console controller playstation xbox", "gaming"),
    "smartwatch": ("Other", "smartwatch watch", "smartwatch watch"),
    "apple-watch": ("Other", "", "smartwatch watch"),
    "band": ("Other", "band", "band"),
    "powerbank": ("Other", "powerbank", "powerbank power bank"),
    "tablet": ("Other", "tablet", "tablet"), "ipad": ("Other", "ipad", "tablet"),
    "monitor": ("Other", "monitor", "monitor"), "speaker": ("Other", "speaker", "speaker"),
    "camera": ("Other", "camera", "camera"), "drone": ("Other", "drone", "drone"),
    "tvbox": ("Other", "tvbox", "tvbox tv box"), "pendrive": ("Other", "pendrive", "pendrive pen drive"),
}
# when a shop has no page for the topic, use this one instead
FALLBACK = {**{b: "phone" for b in ("iphone", "samsung", "google", "xiaomi", "realme", "oneplus", "vivo", "oppo", "honor",
                                    "infinix", "tecno")},
            "macbook": "laptop", "gaming-laptop": "laptop", "airpods": "earbuds", "earbuds": "headphone", "ipad": "tablet",
            "gaming-mouse": "mouse", "gaming-keyboard": "keyboard", "apple-watch": "smartwatch"}
PHONE_BRANDS = {"apple": "iphone", "redmi": "xiaomi",
                **{b: b for b in ("samsung", "google", "xiaomi", "realme", "oneplus", "vivo", "oppo", "honor", "infinix", "tecno")}}
LAPTOP_BRANDS = {"asus", "lenovo", "dell", "hp", "acer", "msi", "chuwi", "walton", "microsoft"}


def topics_for(query: str) -> list[str]:
    """Which topics is this search about?"""
    asked, joined = set(words(query)), query.lower()
    for phrase, word in (("smart watch", "smartwatch"), ("power bank", "powerbank"), ("tv box", "tvbox"), ("pen drive", "pendrive")):
        if phrase in joined:
            asked.add(word)
    if "apple watch" in joined:
        return ["apple-watch"]
    if "gaming" in asked:
        for word in ("laptop", "mouse", "keyboard"):
            if word in asked:
                return [f"gaming-{word}"]
        if asked & {"phone", "headphone", "monitor", "earbud"}:
            asked.discard("gaming")
    found = [topic for topic, (_, keys, _) in TOPICS.items() if asked & set(keys.split())]
    if "phone" in found:
        found = [PHONE_BRANDS[b] for b in asked if b in PHONE_BRANDS] or found
    if not found:
        found = [PHONE_BRANDS[b] for b in asked if b in PHONE_BRANDS]
        if asked & LAPTOP_BRANDS:
            found.append("laptop")
    return list(dict.fromkeys(found))[:3]


# --- Reading a page ----------------------------------------------------------

def _text(node) -> str:
    return re.sub(r"\s+", " ", node.text(separator=" ")).strip() if node else ""


_LABELS = re.compile(  # "Save: 31৳", "SAVE ৳ 45000", "Gift: 500 Tk", "৳ 5,001 OFF", "30৳ Discount"
    r"(?:save|gift)\W*(?:৳|tk\.?|bdt)\s*\d[\d,]*|(?:save|gift)\W*\d[\d,]*\s*(?:৳|tk)"
    r"|(?:৳|tk\.?|bdt)\s*\d[\d,]*\s*(?:off|discount)|\d[\d,]*\s*৳\s*(?:off|discount)", re.I)
_BEFORE = re.compile(r"(?:৳|\btk\.?|\bbdt)\s*(\d[\d,]*(?:\.\d+)?)", re.I)     # ৳1,799
_AFTER = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*৳")                              # 1,799৳


def amounts(text: str, sign_first: bool = True) -> list[float]:
    """Every price in a text, in order, without the 'Save' and 'OFF' labels.

    sign_first says where this shop writes the ৳. It matters: in "IP54 ৳1,799" the 54 is not a price.
    """
    return [number(a) for a in (_BEFORE if sign_first else _AFTER).findall(_LABELS.sub(" ", text))]


def box_prices(box, sign_first: bool = True) -> tuple[float | None, float | None]:
    """(price now, old price) of one product box"""
    old_node = box.css_first("del, s, .price-old")
    old = number(_text(old_node)) if old_node else None
    found = amounts(_text(box), sign_first)
    if old in found:
        found.remove(old)
    if not found:
        return None, None
    if old is None and len(found) > 1 and found[1] > found[0]:
        old = found[1]
    return found[0], old if old and old > found[0] else None


def parse_listing(html: str, site: str, topic: str, product_path: str = "", sign_first: bool = True) -> list[Item]:
    """Products on a category page.

    For every product link we walk up to the smallest box that has a photo and a price. If that box holds
    another product too, we have gone too far and skip it. This does not depend on style names.
    """
    tree = HTMLParser(html)

    def is_product(link) -> bool:
        href = link.attributes.get("href") or ""
        if product_path:
            return urlsplit(urljoin(site, href)).path.startswith(product_path)
        return bool(link.css_first("h2, h3, h4")) or bool(link.parent and link.parent.tag in ("h2", "h3", "h4"))

    def address(link) -> str:
        return urljoin(site, link.attributes.get("href") or "").split("?")[0].split("#")[0]

    category = TOPICS[topic][0]
    items: dict[str, Item] = {}
    for link in tree.css("a[href]"):
        if not is_product(link):
            continue
        url = address(link)
        if url in items:
            continue
        box = link
        while box is not None and not (box.css_first("img") and amounts(_text(box), sign_first)):
            box = box.parent
        if box is None or len({address(a) for a in box.css("a[href]") if is_product(a)}) > 1:
            continue
        photo = box.css_first("img")
        heading = box.css_first("h2, h3, h4")
        name = _text(heading) or re.sub(r"\s*(?:৳|Tk).*$", "", _text(link)) or photo.attributes.get("alt") or ""
        price, old = box_prices(box, sign_first)
        if not name.strip() or not price:
            continue
        source = next((photo.attributes.get(k) for k in ("data-src", "data-original", "src")
                       if (photo.attributes.get(k) or "").strip() and not photo.attributes[k].startswith("data:")), None)
        if not source and photo.attributes.get("srcset"):
            source = photo.attributes["srcset"].split(",")[-1].strip().split(" ")[0]
        low = _text(box).lower()
        sold_out = any(s in low for s in ("out of stock", "stock out", "sold out", "up coming", "upcoming"))
        waiting = "pre order" in low or "pre-order" in low
        facts = [t for t in (_text(li) for li in box.css("li")) if t][:6]
        items[url] = Item(
            external_id=urlsplit(url).path.strip("/"), name=name.strip(), url=url, price=price, currency="BDT", old_price=old,
            image=urljoin(site, source) if source else None,
            category="Other" if topic == "headphone" and "speaker" in name.lower() else category,
            in_stock=False if sold_out else None if waiting else True,
            highlights=(["Pre-order: not in the shop yet"] if waiting else []) + facts, topic=topic)
    return list(items.values())


class CategoryShop(Store):
    country, international = "Bangladesh", False
    pages: dict[str, str] = {}      # topic -> address
    product_path = ""               # start of product addresses, when they have one
    sign_first = True               # "৳1,799" (True) or "1,799৳" (False)
    can_page = False                # may we open ?page=2 ...
    note = "We read the starting price from the shop's category page. The delivery charge is not included."

    def ready(self):
        return self.id not in {s.strip() for s in get_settings().disabled_stores.split(",")}

    def topics(self, query: str) -> list[str]:
        found = []
        for topic in topics_for(query):
            while topic and topic not in self.pages:
                topic = FALLBACK.get(topic)
            if topic:
                found.append(topic)
        return list(dict.fromkeys(found))

    def read(self, topic: str, page: int = 1) -> list[Item]:
        response = polite_get(f"{self.site}/{self.pages[topic]}" + (f"?page={page}" if page > 1 else ""))
        if response.status_code != 200:
            return []
        items = parse_listing(response.text, self.site, topic, self.product_path, self.sign_first)
        for item in items:
            item.seller, item.delivery_min, item.delivery_max = self.name, *self.delivery
        return items

    delivery: tuple = (None, None)

    def search(self, query):
        topics = self.topics(query)
        items, problem = [], None
        for topic in topics:
            last = (3 if len(topics) == 1 else 2) if self.can_page else 1
            for page in range(1, last + 1):
                key = f"shop:{self.id}:{topic}:{page}"
                if cache.get(key):      # read a moment ago, already in our database
                    continue
                try:
                    found = self.read(topic, page)
                except StoreError as error:
                    problem = error
                    break
                cache.put(key, 1, get_settings().search_cache_minutes * 60)
                items += found
                if len(found) < 15:     # last page
                    break
        if problem and not items:
            raise problem
        return items

    def refresh(self, external_id, url, topic=None):
        """Read the category page again and find this product in it."""
        if topic not in self.pages:
            return None
        item = next((i for i in self.read(topic) if i.external_id == external_id), None)
        if item:
            item.detailed = True
        return item


# --- The shops ---------------------------------------------------------------

class StarTech(CategoryShop):
    id, name, site = "startech", "Star Tech", "https://www.startech.com.bd"
    search_link = "https://www.startech.com.bd/product/search?search={q}"
    note = "Star Tech does not publish its courier charge, so the total does not include it."
    can_page, sign_first, delivery = True, False, (1, 3)
    pages = {
        "phone": "mobile-phone", "iphone": "apple-iphone", "samsung": "samsung-mobile-phone", "google": "google-pixel-phone",
        "xiaomi": "xiaomi-mobile-phone", "realme": "realme-mobile-phone", "oneplus": "oneplus-mobile-phone",
        "vivo": "vivo-mobile-phone", "oppo": "oppo-mobile-phone", "honor": "honor-mobile-phone",
        "infinix": "infinix-mobile-phone", "tecno": "tecno-mobile-phone", "laptop": "laptop-notebook/laptop",
        "gaming-laptop": "gaming-laptop", "earbuds": "earbuds", "earphone": "earphone", "neckband": "neckband",
        "bluetooth-headphone": "bluetooth-headphone", "headphone": "accessories/headphone", "mouse": "accessories/mouse",
        "gaming-mouse": "gaming-mouse", "keyboard": "accessories/keyboards", "gaming-keyboard": "gaming-keyboard",
        "gaming": "gaming", "smartwatch": "gadget/smart-watch", "apple-watch": "apple-smart-watch", "band": "smart-band",
        "powerbank": "power-bank", "tablet": "tablet-pc", "monitor": "monitor", "speaker": "accessories/bluetooth-speaker",
        "camera": "camera", "drone": "drone", "tvbox": "tv-box", "pendrive": "pen-drive"}

    def ready(self):
        return get_settings().startech_enabled and super().ready()

    def refresh(self, external_id, url, topic=None):
        response = polite_get(url)       # its product page also gives photos, rating and specifications
        return parse_startech_product(response.text, url) if response.status_code == 200 else None


class AppleGadgets(CategoryShop):
    id, name, site = "applegadgets", "Apple Gadgets", "https://www.applegadgetsbd.com"
    search_link, product_path = "https://www.applegadgetsbd.com/search/{q}", "/product/"
    pages = {t: f"category/{p}" for t, p in {
        "phone": "mobile-phone", "iphone": "iphone", "samsung": "samsung-mobile-phone", "google": "google-mobile-phone",
        "xiaomi": "xiaomi-mobile-phone", "realme": "realme-mobile-phone", "oneplus": "oneplus-mobile-phone",
        "vivo": "vivo-mobile-phone", "oppo": "oppo-mobile-phone", "honor": "honor-mobile-phone", "laptop": "laptops",
        "macbook": "macbook", "gaming-laptop": "gaming-laptop", "earbuds": "earbuds", "airpods": "airpods",
        "earphone": "earphone", "neckband": "neckband", "headphone": "headphone", "bluetooth-headphone": "bluetooth-headphone",
        "mouse": "mouse", "keyboard": "keyboards", "gaming": "gaming-accessories", "smartwatch": "smart-watch",
        "apple-watch": "apple-smart-watch", "band": "smart-band", "powerbank": "power-bank", "tablet": "tablet", "ipad": "ipad",
        "monitor": "monitor", "speaker": "bluetooth-speaker", "drone": "drone", "tvbox": "tv-box", "pendrive": "pen-drive"}.items()}


class GadgetAndGear(CategoryShop):
    id, name, site = "gadgetandgear", "Gadget & Gear", "https://gadgetandgear.com"
    search_link, product_path = "https://gadgetandgear.com", "/product/"
    pages = {t: f"category/{p}" for t, p in {
        "phone": "phone", "iphone": "iphone", "samsung": "samsung-mobile-phone", "xiaomi": "xiaomi-mobile-phone",
        "realme": "realme-mobile-phone", "oneplus": "oneplus", "oppo": "oppo", "honor": "honor-mobile-phone",
        "tecno": "tecno-mobile-phone", "macbook": "macbook", "airpods": "airpods", "headphone": "headphone-speaker",
        "keyboard": "keyboard", "gaming": "video-games", "smartwatch": "watch", "apple-watch": "apple-watch",
        "tablet": "tablets", "ipad": "ipad", "speaker": "speakers", "camera": "camera", "drone": "drone"}.items()}


class TechLand(CategoryShop):
    id, name, site = "techland", "TechLand", "https://www.techlandbd.com"
    search_link = "https://www.techlandbd.com"
    pages = {
        "phone": "smartphone-and-tablet/smartphone", "laptop": "shop-laptop-computer",
        "earbuds": "accessories/headphone-speaker/earbuds", "headphone": "accessories/headphone-speaker/shop-headphones-headsets",
        "smartwatch": "gadget-accessories/smart-watch-gadget/smart-watch", "monitor": "monitor-and-display",
        "mouse": "accessories/shop-computer-mouse"}


class Skyland(CategoryShop):
    id, name, site = "skyland", "Skyland", "https://www.skyland.com.bd"
    search_link = "https://www.skyland.com.bd"
    can_page, sign_first = True, False
    pages = {"laptop": "laptop-notebook", "monitor": "monitor", "mouse": "accessories/mouse", "keyboard": "accessories/keyboard",
             "powerbank": "accessories/power-bank", "tablet": "tablet", "gaming": "gaming", "camera": "camera"}


SHOPS = [StarTech, AppleGadgets, GadgetAndGear, TechLand, Skyland]


def parse_startech_product(html: str, url: str) -> Item | None:
    tree = HTMLParser(html)
    title = tree.css_first("h1")
    facts, specs, price, old = {}, [], None, None
    for row in tree.css("tr"):
        cells = row.css("td, th")
        if len(cells) != 2:
            continue
        label, value = _text(cells[0]).rstrip(": "), _text(cells[1])
        if label == "Price" and price is None:
            price, old = box_prices(cells[1], False)
        elif label in ("Regular Price", "Status", "Product Code", "Brand"):
            facts.setdefault(label, value)
        elif label and value:
            specs.append([label, value])
    if not title or not price:
        return None
    photos = []
    for link in tree.css("a[href*='/image/cache/catalog/']"):
        href = urljoin(StarTech.site, link.attributes["href"])
        if re.search(r"-500x500\.(webp|jpe?g|png)$", href) and href not in photos:
            photos.append(href)
    text = tree.body.text(separator=" ") if tree.body else ""
    rating = re.search(r"(\d(?:\.\d+)?)\s+out of\s+5", text)
    reviews = re.search(r"Reviews\s*\((\d+)\)", text)
    highlights = []
    for heading in tree.css("h2"):
        if _text(heading) == "Key Features" and heading.parent:
            highlights = [t for t in (_text(li) for li in heading.parent.css("li")) if t and "View More" not in t]
            break
    old = old or number(facts.get("Regular Price"))
    return Item(
        external_id=urlsplit(url).path.strip("/"), name=_text(title), url=url, price=price, currency="BDT",
        old_price=old if old and old > price else None, image=photos[0] if photos else None, images=photos[:6],
        brand=facts.get("Brand"), seller="Star Tech",
        in_stock=facts["Status"].lower() == "in stock" if "Status" in facts else None,
        delivery_min=1, delivery_max=3, rating=float(rating.group(1)) if rating else None,
        reviews=int(reviews.group(1)) if reviews else None, highlights=highlights[:8], specs=specs[:60], detailed=True)
