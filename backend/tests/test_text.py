import pytest

from app import text
from app.stores.base import parse_robots, robots_allow
from app.stores.shops import AppleGadgets, GadgetAndGear, Skyland, TechLand, StarTech, amounts, parse_listing, topics_for
from tests.conftest import OTHER, PAGES


@pytest.mark.parametrize("query,words,low,high,city", [
    ("cheapest wireless earbuds under 5000 BDT delivered to Chattogram", ["earbud"], None, 5000, "Chattogram"),
    ("laptop under 1 lakh", ["laptop"], None, 100000, None),
    ("phone between 15k and 20k", ["phone"], 15000, 20000, None),
    ("iphone 15 128 gb", ["iphone", "15", "128gb"], None, None, None),
    ("gaming mouse below ৳2,500", ["gaming", "mouse"], None, 2500, None),
    ("iphone 17 pro max", ["iphone", "17", "pro", "max"], None, None, None),
    ("earbuds max 3000", ["earbud"], None, 3000, None),
    ("best laptop for students", ["laptop"], None, None, None),
])
def test_query(query, words, low, high, city):
    assert text.parse_query(query) == {"words": words, "min": low, "max": high, "city": city}


def test_same_product():
    same = text.same_product
    assert same("Apple iPhone 15 128GB Black", "iPhone 15 (128 GB) Blue - Unlocked")
    assert not same("iPhone 15 128GB", "iPhone 15 Pro 128GB")
    assert not same("iPhone 15 128GB", "iPhone 15 256GB")
    assert not same("iPhone 15", "iPhone 14")
    assert same("Sony WH-1000XM5 Wireless Headphone", "Sony WH-1000XM5 Noise Cancelling Headphones Silver")
    assert not same("JBL Wave 200 TWS", "JBL Tune 200 TWS")
    assert same("iPhone Air", "Apple iPhone Air") or same("iPhone Air", "iPhone Air")
    assert not same("iPhone 17 Pro Max", "iPhone 17 Pro Max - Limited Edition") and not same("iPhone 17", "iPhone 17e")
    assert same("Edifier X1 Lite TWS Earbuds", "Edifier X1 Lite True Wireless Earbuds (Black)")
    assert same('Lenovo IdeaPad 1 15AMN7 Ryzen 5 7520U 15.6" FHD Laptop', "Lenovo IdeaPad 1 15AMN7 Ryzen 5 7520U 16GB RAM 512GB SSD Laptop")
    assert not same("Lenovo IdeaPad 15AMN7 Ryzen 5 7520U Laptop", "Lenovo IdeaPad 15AMN7 Ryzen 3 7320U Laptop")
    assert same("Xiaomi Redmi A7 4GB/64GB", "Redmi A7")


@pytest.mark.parametrize("query,topics", [
    ("wireless earbuds", ["earbuds"]), ("redmi buds 5", ["earbuds"]), ("iphone 15", ["iphone"]), ("samsung phone", ["samsung"]),
    ("gaming mouse", ["gaming-mouse"]), ("asus laptop", ["laptop"]), ("smart watch", ["smartwatch"]), ("power bank", ["powerbank"]),
    ("rice cooker", []), ("redmi a7", ["xiaomi"]), ("apple watch", ["apple-watch"]), ("airpods pro", ["airpods"])])
def test_topics(query, topics):
    assert topics_for(query) == topics


def test_shop_without_the_page_uses_the_next_best():
    assert TechLand().topics("iphone 17") == ["phone"] and GadgetAndGear().topics("jbl earbuds") == ["headphone"]
    assert Skyland().topics("iphone 17") == [] and AppleGadgets().topics("macbook air") == ["macbook"]


def test_amounts():
    assert amounts("SAVE ৳ 45000 Tk. 2,29,999 Tk. 2,74,999") == [229999, 274999]
    assert amounts("৳ 185,499 ৳190,500 ৳ 5,001 OFF") == [185499, 190500]
    assert amounts("Save: 31৳ Cable 1.2m 99৳ 130৳", False) == [99, 130]
    assert amounts("Bluetooth 5.4, IP54 ৳1,799 ৳2,190") == [1799, 2190]
    assert amounts("Gift: 500 Tk Star Tech Gift Voucher 38,000৳", False) == [38000] and amounts("TBA !") == []


def test_startech_page():
    import re
    page = PAGES["earbuds"]
    want = [("Realme Buds T300 TWS Earbuds", 4499, 4999, True), ("Redmi Buds 5 True Wireless Earbuds", 3999, None, True), ("JBL Wave 200 TWS Earbuds", 5540, None, False)]
    for html in (page, re.sub(r'class="[^"]*"', "", page).replace("<span>4,999৳</span>", "<del>4,999৳</del>")):   # also without style names
        assert [(i.name, i.price, i.old_price, i.in_stock) for i in parse_listing(html, StarTech.site, "earbuds", sign_first=False)] == want


def test_other_shop_pages():
    def read(shop, topic):
        return [(i.name, i.price, i.old_price, i.in_stock) for i in parse_listing(OTHER[f"{shop.site}/{shop.pages[topic]}"], shop.site, topic, shop.product_path, shop.sign_first)]
    assert read(AppleGadgets, "iphone")[:2] == [("iPhone 17 Pro Max", 148499, 159999, True), ("iPhone 17 Pro", 147999, None, True)]
    assert read(AppleGadgets, "iphone")[3] == ("iPhone 17e", 77500, None, None) and len(read(AppleGadgets, "iphone")) == 5
    assert read(GadgetAndGear, "iphone") == [("iPhone 17 Pro Max", 193999, 208999, True), ("iPhone 17 Pro", 181499, 192999, True)]
    assert read(TechLand, "earbuds")[0] == ("Edifier X1 Lite True Wireless Earbuds (Black)", 1799, 2190, True)
    assert [r[3] for r in read(Skyland, "laptop")] == [True, False]
    photo = parse_listing(OTHER["https://gadgetandgear.com/category/iphone"], GadgetAndGear.site, "iphone", "/product/")[0].image
    assert photo == "https://cdn.gg/iphone-17-pro-max-2.webp"


def test_robots():
    rules = parse_robots("User-agent: *\nAllow: /\nDisallow: /*product_id=\nDisallow: /product/search?\n\nUser-agent: Bad\nDisallow: /")
    assert robots_allow(rules, "/earbuds?page=2")
    assert not robots_allow(rules, "/product/search?search=x")
    assert not robots_allow(rules, "/x?product_id=3")
    assert robots_allow([], "/anything")
    assert not robots_allow(parse_robots("User-agent: *\nDisallow: /catalog/"), "/catalog/?q=phone")
