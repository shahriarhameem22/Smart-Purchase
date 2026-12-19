"""Understanding product words: search text, budgets, categories and 'is this the same product?'"""
import re
from functools import lru_cache

# Words people type that are not part of the product name
SOFT = set("""a an the for of in on at to with and or is are me my i find show get buy want need give tell please search
best cheap cheapest cheaper good great top latest new deal deals offer offers price prices cost costs under below above over
between within less more than maximum minimum budget bdt tk taka usd dollar lakh k delivered delivery deliver fast
fastest ship shipping online bangladesh dhaka chattogram chittagong sylhet khulna rajshahi barishal barisal rangpur mymensingh
gazipur wireless bluetooth true any some what which where student students compare store stores product products official
item items option options from by around about recommend suggest""".split())
SAME = {"cellphone": "phone", "smartphone": "phone", "mobile": "phone", "tws": "earbud", "bud": "buds",
        "earbuds": "earbud", "notebook": "laptop", "headset": "headphone"}
PLURAL = re.compile(r"^(earbud|laptop|phone|smartphone|headphone|headset|earphone|keyboard|monitor|tablet|camera|speaker|"
                    r"drone|smartwatch|neckband|band|cable|charger|console|controller|airpod|notebook|mobile|case|cover)s$")
VARIANTS = {"limited", "duo", "pro", "max", "plus", "ultra", "mini", "lite", "air", "fe", "se", "neo", "edge", "fold", "flip"}
COLORS = set("""black white blue red green pink purple silver gold grey gray yellow orange titanium graphite midnight
starlight natural desert teal beige navy""".split())
ACCESSORY = re.compile(r"\b(case|cases|cover|covers|protector|tempered|skin|pouch|strap|holder|stand|sticker|"
                       r"replacement|ear ?pads?|cushions?|eartips?|ear tips|bag|sleeve|screen glass|for parts|box only)\b", re.I)
CITIES = {"dhaka": "Dhaka", "chattogram": "Chattogram", "chittagong": "Chattogram", "sylhet": "Sylhet", "khulna": "Khulna",
          "rajshahi": "Rajshahi", "barishal": "Barishal", "barisal": "Barishal", "rangpur": "Rangpur",
          "mymensingh": "Mymensingh", "gazipur": "Gazipur"}


def tokens(text: str) -> list[str]:
    text = re.sub(r"(\d)\s+(gb|tb|mah|hz|inch)\b", r"\1\2", text.lower().replace("’", "'"))
    found = re.findall(r"[a-z]+[a-z0-9]*|\d+(?:\.\d+)?(?:[a-z][a-z0-9]*)?", text)
    return [SAME.get(t2, t2) for t in found for t2 in [PLURAL.sub(r"\1", t)]]


_BUDGET = [
    (re.compile(r"(?:between|from)\s*(?:bdt|tk|৳)?\s*([\d,.]+)\s*(k|lakh)?\s*(?:to|and|-)\s*(?:bdt|tk|৳)?\s*([\d,.]+)\s*(k|lakh)?\b", re.I), "range"),
    (re.compile(r"(?:under|below|less than|within|max(?:imum)?|up ?to|<)\s*(?:bdt|tk\.?|৳)?\s*([\d][\d,.]*)\s*(k|lakh)?\b", re.I), "max"),
    (re.compile(r"(?:over|above|more than|min(?:imum)?|>)\s*(?:bdt|tk\.?|৳)?\s*([\d][\d,.]*)\s*(k|lakh)?\b", re.I), "min"),
]


def _amount(digits: str, unit: str | None) -> float | None:
    try:
        value = float(digits.replace(",", "").rstrip("."))
    except ValueError:
        return None
    return value * {"k": 1000, "lakh": 100000}.get((unit or "").lower(), 1)


def parse_query(text: str) -> dict:
    """'cheapest earbuds under 5000 in Chattogram' -> words, budget and city"""
    low = high = None
    rest = text
    for pattern, kind in _BUDGET:
        match = pattern.search(rest)
        if not match:
            continue
        g = match.groups()
        if kind == "range":
            low, high = _amount(g[0], g[1] or g[3]), _amount(g[2], g[3])
        elif kind == "max":
            high = _amount(*g)
        else:
            low = _amount(*g)
        rest = rest[:match.start()] + " " + rest[match.end():]
        if kind == "range":
            break
    city = next((CITIES[t] for t in re.findall(r"[a-z]+", text.lower()) if t in CITIES), None)
    return {"words": words(rest), "min": low, "max": high, "city": city}


def words(text: str) -> list[str]:
    return list(dict.fromkeys(t for t in tokens(text) if t not in SOFT))


def clean_query(text: str) -> str:
    """The words to send to a store's own search (keeps 'wireless', drops budgets and chat words)."""
    for pattern, _ in _BUDGET:
        text = pattern.sub(" ", text)
    keep = [w for w in re.findall(r"[\w.+-]+", text.lower()) if w not in SOFT or w in ("wireless", "bluetooth")]
    return " ".join(keep)


def matches(asked: list[str], name: str, search_text: str) -> bool:
    """Every word must appear. Bare numbers ('15' in 'iphone 15') must be in the product name itself."""
    in_name, anywhere = set(tokens(name)), set(search_text.split())
    glued = re.sub(r"[^a-z0-9]", "", name.lower())
    for word in asked:
        if word in in_name:
            continue
        if word.isdigit():
            return False
        if word in anywhere or (word == "buds" and "earbud" in anywhere) or (len(word) > 3 and word in glued):
            continue
        return False
    return True


def extra_variants(asked: list[str], name: str) -> int:
    """1 for 'iPhone 15 Pro' when only 'iphone 15' was asked, so the exact model comes first."""
    return len((set(tokens(name)) & VARIANTS) - set(asked)) if any(w[0].isdigit() for w in asked) else 0


_KINDS = [
    ("Gaming", r"gaming|playstation|xbox|controller|console|nintendo"),
    ("Headphones", r"earbud|airpod|headphone|headset|earphone|neckband|buds\b|tws|wh-1000|wf-1000"),
    ("Laptop", r"laptop|notebook|macbook|vivobook|ideapad|thinkpad|zenbook|chromebook"),
    ("Mobile", r"smart ?phone|iphone|galaxy [asmzf] ?\d|pixel \d|redmi (note )?[a-z]?\d|mobile phone|5g phone|unlocked"),
]


def guess_category(name: str) -> str:
    return next((kind for kind, rule in _KINDS if re.search(rule, name, re.I)), "Other")


BRANDS = """Apple Samsung Xiaomi Redmi Realme OnePlus Oppo Vivo Honor Infinix Tecno Google Nokia Motorola Huawei ZTE Symphony
Helio Sony JBL Anker Soundcore Baseus Ugreen Haylou QCY Edifier Havit Hoco Oraimo Yison WiWU Bose Sennheiser Beats Skullcandy
Logitech Razer Redragon Fantech A4Tech Rapoo HP Dell Lenovo Asus Acer MSI Gigabyte Microsoft Walton Chuwi LG BenQ Amazfit
Garmin Fitbit Canon Nikon Fujifilm DJI GoPro Nothing HyperX SteelSeries Corsair Joyroom Remax Awei Onikuma""".split()
_BY_PRODUCT = {"iphone": "Apple", "ipad": "Apple", "macbook": "Apple", "airpod": "Apple", "airpods": "Apple",
               "galaxy": "Samsung", "pixel": "Google", "poco": "Xiaomi", "redmi": "Redmi"}


def guess_brand(name: str) -> str | None:
    found = re.findall(r"[a-z0-9]+", name.lower())
    known = {b.lower(): b for b in BRANDS}
    return next((known[w] for w in found[:4] if w in known), None) or next(
        (_BY_PRODUCT[w] for w in found if w in _BY_PRODUCT), None)


_FEATURES = [
    ("Noise Cancellation", r"\banc\b|noise[- ]cancel"),
    ("Water Resistant", r"\bip[x\d]\d\b|water ?(resist|proof)"),
    ("Long Battery Life", r"\b([3-9]\d|1\d\d) ?(h|hr|hrs|hours)\b|\b([5-9]\d{3}) ?mah"),
    ("Bluetooth 5.3+", r"bluetooth(?: version)?[: ]*v?(5\.[3-9]|6\.\d)"),
    ("Fast Charging", r"fast charg|quick charg|\b([2-9]\d|1\d\d) ?w\b"),
    ("5G", r"\b5g\b"),
]


def features(text: str) -> list[str]:
    return [name for name, rule in _FEATURES if re.search(rule, text, re.I)]


def storage(text: str) -> str | None:
    """Storage size. RAM sizes are smaller than 64GB, so those are ignored."""
    sizes = [(int(n) * (1024 if u.lower() == "tb" else 1), f"{n}{u.upper()}")
             for n, u in re.findall(r"\b(\d{1,4})\s?(GB|TB)\b", text, re.I)]
    sizes = [s for s in sizes if 64 <= s[0] <= 8192]
    return max(sizes)[1] if sizes else None


_NOISE = SOFT | COLORS | set("""earbud headphone phone laptop earphone gaming warranty year month version global unlocked dual
sim 5g 4g edition anc enc noise cancelling canceling cancellation active ear over stereo original mic microphone type usb c gb ram
rom inch fhd hd display android brand free case box only dark light cosmic phantom space sealed""".split())


@lru_cache(maxsize=20000)
def _identity(name: str):
    """The words that make this product this product, its model numbers, and its storage."""
    important = frozenset(t for t in tokens(name) if t not in _NOISE and not re.fullmatch(r"\d+(gb|tb|w|mah|hz)|\d+(\.\d+)?inch|\d+\.\d+", t))
    return important, frozenset(t for t in important if any(c.isdigit() for c in t)), storage(name)


def same_product(a: str, b: str) -> bool:
    """Careful comparison: model numbers, storage and variant words must agree."""
    (ta, da, sa), (tb, db, sb) = _identity(a), _identity(b)
    if sa and sb and sa != sb:
        return False
    if len(ta) > 1 and ta == tb:                     # "iPhone Air" has no model number
        return True
    codes = {t for t in da & db if len(t) >= 6 and any(c.isalpha() for c in t)}
    if codes:                                        # a laptop code such as 15AMN7 or D1652DA; the processor must agree too
        chip = re.compile(r"\d{4,5}[a-z]{1,2}")
        ca, cb = ({t for t in s if chip.fullmatch(t)} - codes for s in (da, db))
        return not (ca and cb and ca != cb)
    digits = [da, db]
    if digits[0] != digits[1] or not digits[0] or (ta & VARIANTS) != (tb & VARIANTS):
        return False
    shared = len(ta & tb)
    return shared >= 2 and shared / min(len(ta), len(tb)) >= 0.75
