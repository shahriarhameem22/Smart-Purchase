import os

os.environ.update(DATABASE_URL=os.getenv("TEST_DATABASE_URL", "sqlite:///./test.db"), REDIS_URL=os.getenv("TEST_REDIS_URL", ""),
                  CRON_SECRET="cron-test", SECRET_KEY="test-secret-key-with-more-than-32-characters", LLM_API_KEY="", LLM_BASE_URL="",
                  LLM_MODEL="", WOOCOMMERCE_STORES="", EBAY_CLIENT_ID="", EBAY_CLIENT_SECRET="")

import pytest
from fastapi.testclient import TestClient

from app import cache, fx
from app.db import Base, engine
from app.main import app
from app.stores import shops
from tests.pages import PRODUCT, applegadgets, box, category, gadgetandgear, skyland, techland


class Answer:
    def __init__(self, text, status_code=200):
        self.text, self.status_code = text, status_code


PAGES = {
    "earbuds": category(
        box("Realme Buds T300 TWS Earbuds", "realme-buds-t300", 4499, 4999, ["ANC", "Bluetooth: 5.3", "Battery: 40 hours", "IP55"]),
        box("Redmi Buds 5 True Wireless Earbuds", "redmi-buds-5", 3999, None, ["ANC", "Bluetooth: 5.3"]),
        box("JBL Wave 200 TWS Earbuds", "jbl-wave-200", 5540, None, ["Deep bass"], "Out of Stock"),
        box("Future Buds TWS", "future-buds", "To be announced", None, [], "Up Coming")),
    "apple-iphone": category(
        box("iPhone 15 Pro 128GB", "iphone-15-pro", 120000), box("iPhone 15 128GB", "iphone-15", 85000, 95000),
        box("iPhone 14 128GB", "iphone-14", 70000), box("iPhone 17 Pro Max", "iphone-17-pro-max", 190000)),
    "laptop-notebook/laptop": category(box('Lenovo IdeaPad 1 15AMN7 Ryzen 5 7520U 15.6" FHD Laptop', "ideapad-1", 79999, 105000)),
    "xiaomi-mobile-phone": category(box("Redmi A7", "redmi-a7", 16000, 16999, ['Display: 6.88"', "Features: 5200mAh Battery"])),
}
OTHER = {
    "https://www.applegadgetsbd.com/category/iphone": applegadgets(
        ("iPhone 17 Pro Max", "iphone-17-pro-max", 148499, 159999, "Shop Now"), ("iPhone 17 Pro", "iphone-17-pro", 147999, None, "Shop Now"),
        ("iPhone Air", "iphone-air", 116499, None, "Shop Now"), ("iPhone 17e", "iphone-17e", 77500, None, "Pre Order"),
        ("iPhone 17 Pro Max - Limited Edition", "iphone-17-pro-max-limited-edition", 249999, None, "Pre Order")),
    "https://gadgetandgear.com/category/iphone": gadgetandgear(
        ("iPhone 17 Pro Max", "iphone-17-pro-max", 193999, 208999), ("iPhone 17 Pro", "iphone-17-pro", 181499, 192999), ("iPhone Air", "iphone-air", 0, 0)),
    "https://www.techlandbd.com/accessories/headphone-speaker/earbuds": techland(
        ("Edifier X1 Lite True Wireless Earbuds (Black)", "edifier-x1-lite-black", 1799, 2190), ("Edifier X1 Lite True Wireless Earbuds - White", "edifier-x1-lite-white", 1850, 2190)),
    "https://www.skyland.com.bd/laptop-notebook": skyland(
        ('Lenovo IdeaPad 1 15AMN7 Ryzen 5 7520U 15.6" FHD Laptop', "lenovo-15amn7", 78500, 105000, "In Stock"), ("Asus Vivobook Go", "asus-go", 60000, 65000, "Out of Stock")),
}
STATE = {"price": "16,000", "status": "In Stock", "down": False}


@pytest.fixture(autouse=True)
def fake_web(monkeypatch):
    STATE.update(price="16,000", status="In Stock", down=False)

    def get(url):
        if STATE["down"]:
            from app.stores import StoreError
            raise StoreError("The store could not be reached.")
        if "startech" not in url:
            return Answer(OTHER.get(url, "<html></html>"))
        slug = url.split(".com.bd/")[1]
        if slug == "redmi-a7":
            return Answer(PRODUCT.format(**STATE))
        return Answer(PAGES.get(slug, category()))
    monkeypatch.setattr(shops, "polite_get", get)
    rates = {"rates": {"USD": 1, "BDT": 124.569347, "EUR": 0.935268}, "updated_at": "2026-12-19T00:02:31+00:00", "fresh": True}
    monkeypatch.setattr(fx, "get_rates", lambda db: rates)
    for module in ("app.catalog", "app.jobs"):
        monkeypatch.setattr(f"{module}.get_rates", lambda db: rates)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    cache._memory.clear()
    if cache._client:
        cache._client.flushdb()


@pytest.fixture
def api():
    return TestClient(app)


@pytest.fixture
def user(api):
    data = api.post("/api/auth/signup", json={"name": "Test User", "email": "Test@Example.com", "password": "password-1"}).json()
    api.headers["Authorization"] = f"Bearer {data['token']}"
    return data["user"]
