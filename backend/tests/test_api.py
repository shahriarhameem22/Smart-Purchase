from datetime import timedelta

from sqlalchemy import select

from app import jobs
from app.catalog import rank, save_items, total_cost
from app.db import SessionLocal
from app.models import Alert, Listing, Notification, PricePoint, now
from app.stores import Item
from tests.conftest import STATE


def find(api, q, **params):
    answer = api.get("/api/search", params={"q": q, **params})
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_search_budget_and_store_status(api):
    data = find(api, "cheapest wireless earbuds under 5000 BDT delivered to Chattogram")
    assert [r["name"] for r in data["results"]] == [
        "Edifier X1 Lite True Wireless Earbuds (Black)", "Edifier X1 Lite True Wireless Earbuds - White", "Redmi Buds 5 True Wireless Earbuds", "Realme Buds T300 TWS Earbuds"]
    assert data["city"] == "Chattogram"
    states = {s["id"]: s for s in data["stores"]}
    assert states["startech"]["status"] == "live" and states["startech"]["count"] == states["techland"]["count"] == 2
    assert states["amazon"]["status"] == states["daraz"]["status"] == "not_connected" and states["daraz"]["message"]
    cost = data["results"][2]["cost"]
    assert cost["total"] == 3999 and cost["shipping"] is None and cost["complete"] is False and cost["duty"] == 0
    assert set(data["results"][3]["features"]) >= {"Noise Cancellation", "Bluetooth 5.3+", "Water Resistant"}


def test_exact_model_first(api):
    names = [r["name"] for r in find(api, "iphone 15")["results"]]
    assert names == ["iPhone 15 128GB", "iPhone 15 Pro 128GB"]


def test_same_product_across_shops(api):
    """The heart of the project: one product, every shop, lowest price first."""
    from app.catalog import store_prices
    data = find(api, "iphone 17 pro max")
    top = data["results"][0]
    shops = store_prices(data["results"], top)
    assert [(o["store"]["name"], o["cost"]["total"]) for o in shops] == [("Apple Gadgets", 148499), ("Star Tech", 190000), ("Gadget & Gear", 193999)]
    others = api.get(f"/api/listings/{shops[0]['id']}").json()["others"]
    assert [o["store"]["name"] for o in others] == ["Star Tech", "Gadget & Gear"]
    said = chat(api, "price of iphone 17 pro max")["reply"]
    assert "cheapest at Apple Gadgets" in said and "Star Tech ৳190,000" in said and "Gadget & Gear ৳193,999" in said
    laptops = find(api, "lenovo ideapad 15amn7 laptop")["results"]
    assert len({o["store"]["id"] for o in laptops}) == 2 and len({o["group"] for o in laptops}) == 1


def test_other_shop_refresh_keeps_category(api):
    with SessionLocal() as db:
        item = find(api, "iphone 17 pro max")["results"][0]
        row = db.get(Listing, item["id"])
        from app.catalog import refresh_listing
        assert row.topic == "iphone" and refresh_listing(db, row) and row.category == "Mobile"


def test_currency(api):
    item = find(api, "redmi a7", currency="USD")["results"][0]
    assert item["cost"]["total"] == round(16000 / 124.569347, 2)
    assert api.get("/api/search", params={"q": "redmi", "currency": "XXX"}).status_code == 422


def test_import_total():
    item = Listing(price=100, currency="USD", shipping=15, international=True)
    assert total_cost(item, {"USD": 1, "BDT": 118}, "BDT", 20)["total"] == 16284      # the example in the design
    assert total_cost(item, {}, "BDT", 20) is None
    item.shipping = None
    assert total_cost(item, {"USD": 1}, "USD", 20) | {} and not total_cost(item, {"USD": 1}, "USD", 20)["complete"]


def test_rank_orders():
    def offer(i, total, days, rating, stock=True):
        return {"id": i, "cost": {"total": total}, "delivery_max": days, "rating": rating, "in_stock": stock}
    offers = [offer(1, 100, 20, 4), offer(2, 105, 2, 4.8), offer(3, 50, 1, 5, False)]
    assert rank(offers)[0]["id"] == 2 and rank(offers, "cheapest")[0]["id"] == 1 and rank(offers, "fastest")[0]["id"] == 2


def test_store_down_is_reported(api):
    find(api, "redmi a7")
    STATE["down"] = True
    from app import cache
    cache._memory.clear()
    if cache._client:
        cache._client.flushdb()
    data = find(api, "redmi a7")
    star = next(s for s in data["stores"] if s["id"] == "startech")
    assert star["status"] == "error" and star["message"]
    assert len(data["results"]) == 1          # the last real price is still shown, with its time


def test_product_page(api):
    item = find(api, "redmi a7")["results"][0]
    data = api.get(f"/api/listings/{item['id']}").json()
    assert data["live"] and data["rating"] == 5 and data["reviews"] == 1 and len(data["images"]) == 2
    assert ["Internal Storage", "64GB"] in data["specs"] and data["category"] == "Mobile" and data["brand"] == "Redmi"
    assert len(data["history"]) == 1 and len(data["search_links"]) == 4
    assert api.get("/api/listings/9999").status_code == 404


def test_accounts(api, user):
    assert user["email"] == "test@example.com"
    assert api.post("/api/auth/signup", json={"name": "Again", "email": "TEST@example.com", "password": "password-1"}).status_code == 409
    assert api.post("/api/auth/login", json={"email": "test@example.com", "password": "wrong"}).status_code == 401
    assert api.patch("/api/me", json={"currency": "USD", "duty_rate": 35}).json()["duty_rate"] == 35
    old = dict(api.headers)
    new = api.post("/api/me/password", json={"current": "password-1", "new": "password-2"}).json()["token"]
    assert api.get("/api/me", headers=old).status_code == 401
    api.headers["Authorization"] = f"Bearer {new}"
    assert api.get("/api/me").status_code == 200
    assert api.post("/api/me/delete", json={"password": "password-2"}).status_code == 200
    assert api.get("/api/me").status_code == 401


def test_private_data_is_private(api, user):
    item = find(api, "redmi a7")["results"][0]["id"]
    alert = api.post("/api/alerts", json={"listing_id": item, "target_price": 15000}).json()["id"]
    other = api.post("/api/auth/signup", json={"name": "Other", "email": "o@example.com", "password": "password-1"}).json()["token"]
    headers = {"Authorization": f"Bearer {other}"}
    assert api.delete(f"/api/alerts/{alert}", headers=headers).status_code == 404
    assert api.get("/api/alerts", headers=headers).json() == []
    api.headers.pop("Authorization")
    for path in ("alerts", "saved", "orders", "comparisons", "notifications", "me/summary"):
        assert api.get(f"/api/{path}").status_code == 401


def test_saved_orders_comparisons(api, user):
    ids = [r["id"] for r in find(api, "earbuds")["results"]]
    for _ in range(2):
        assert api.post("/api/saved", json={"listing_id": ids[0]}).status_code == 201
    assert len(api.get("/api/saved").json()) == 1
    api.post("/api/comparisons", json={"name": "Earbuds", "listing_ids": ids[:3]})
    assert len(api.get("/api/comparisons").json()[0]["items"]) == 3
    realme = next(r["id"] for r in find(api, "realme buds")["results"])
    api.post("/api/orders", json={"listing_id": realme, "paid": 4499})
    summary = api.get("/api/me/summary").json()
    assert (summary["saved"], summary["comparisons"], summary["orders"], summary["money_saved"]) == (1, 1, 1, 500)
    assert api.delete(f"/api/saved/{ids[0]}").status_code == 200 and api.get("/api/saved").json() == []


def age(listing_id):
    with SessionLocal() as db:
        db.get(Listing, listing_id).last_checked = now() - timedelta(hours=2)
        db.commit()


def test_alert_life(api, user):
    """Price drop, no repeat, back in stock, expiry and renewal, through the real job code."""
    item = find(api, "redmi a7")["results"][0]["id"]
    api.post("/api/alerts", json={"listing_id": item, "target_price": 15500})

    def round_(price="16,000", status="In Stock"):
        STATE.update(price=price, status=status)
        age(item)
        with SessionLocal() as db:
            jobs.update_watched(db)
            return jobs.check_alerts(db)
    assert round_() == 0
    assert round_("15,000") == 1
    assert round_("15,000") == 0
    assert round_("14,500") == 1
    assert round_("16,500", "Out Of Stock") == 0
    assert api.get("/api/alerts").json()[0]["status"] == "out_of_stock"
    assert round_("16,500") == 1
    notes = api.get("/api/notifications").json()
    assert notes["unread"] == 3 and notes["items"][0]["title"] == "Back in stock"
    api.post("/api/notifications/read")
    assert api.get("/api/notifications").json()["unread"] == 0
    with SessionLocal() as db:
        db.scalar(select(Alert)).expires_at = now() - timedelta(days=1)
        db.commit()
    assert round_("16,500") == 1 and round_("16,500") == 0
    alert = api.get("/api/alerts").json()[0]
    assert alert["status"] == "expired" and len(alert["history"]) == 4
    api.patch(f"/api/alerts/{alert['id']}", json={"days": 30})
    assert api.get("/api/alerts").json()[0]["status"] == "watching"


def test_full_job_and_secret(api):
    assert api.post("/api/internal/update").status_code == 403
    assert api.post("/api/internal/update", headers={"X-Cron-Secret": "cron-test"}).status_code == 202
    with SessionLocal() as db:
        assert db.query(Listing).count() >= 6
    deals = api.get("/api/trending").json()
    assert deals and all(d["cost"]["old_price"] > d["cost"]["price"] for d in deals)


def test_price_points_only_on_change():
    with SessionLocal() as db:
        for price in (10, 10, 9):
            save_items(db, "startech", [Item("x", "Phone X1", "https://x", price, "BDT")])
        assert [p.price for p in db.scalars(select(PricePoint))] == [10, 9]


def chat(api, message, last=()):
    return api.post("/api/chat", json={"message": message, "last_ids": list(last)}).json()


def test_chat(api):
    got = chat(api, "cheapest wireless earbuds under 5000 BDT delivered to Chattogram")
    assert "Edifier X1 Lite" in got["reply"] and "1,799" in got["reply"] and len(got["products"]) == 4
    assert chat(api, "Set a price alert for this product", [got["products"][0]["id"]])["action"]["type"] == "alert"
    two = chat(api, "Compare iPhone 15 and Redmi A7")
    assert len(two["products"]) == 2 and "Redmi A7" in two["reply"]
    assert "no live price" in chat(api, "phone under 100")["reply"]
    assert "Star Tech" in chat(api, "Which store delivers fastest?")["reply"]
    assert "12,456.93" in chat(api, "convert 100 usd to bdt")["reply"]
    assert chat(api, "hi")["suggestions"] and "Dream Phone" not in chat(api, "dream phone z99")["reply"]


def test_llm_only_gets_real_prices(api, monkeypatch):
    import httpx

    from app import chat as bot
    seen = []

    def server(request):
        import json
        body = json.loads(request.content)
        seen.append(body)
        if len(seen) == 1:
            said = {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "type": "function", "function": {
                "name": "search_products", "arguments": '{"query": "redmi a7"}'}}]}
        else:
            said = {"role": "assistant", "content": "Redmi A7 costs 16,000 taka."}
        return httpx.Response(200, json={"choices": [{"message": said}]})
    real = httpx.Client
    monkeypatch.setattr(bot.httpx, "Client", lambda **k: real(transport=httpx.MockTransport(server), **k))
    for key, value in {"llm_api_key": "k", "llm_base_url": "https://llm/v1", "llm_model": "m"}.items():
        monkeypatch.setattr(bot.get_settings(), key, value)
    got = chat(api, "price of redmi a7?")
    assert got["products"][0]["name"] == "Redmi A7" and "16000" in seen[1]["messages"][-1]["content"]


def test_rate_limit(api):
    codes = [api.post("/api/auth/login", json={"email": "a@example.com", "password": "x"}).status_code for _ in range(12)]
    assert codes[0] == 401 and codes[-1] == 429
