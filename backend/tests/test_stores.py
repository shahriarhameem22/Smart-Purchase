"""Official APIs, tested with answers in the shape their documentation shows."""
from app.stores import apis


def test_ebay(monkeypatch):
    monkeypatch.setattr(apis, "oauth_token", lambda *a: "t")
    monkeypatch.setattr(apis, "request_json", lambda *a, **k: {"itemSummaries": [{
        "itemId": "v1|1|0", "title": "Apple iPhone 15 128GB", "price": {"value": "499.00", "currency": "USD"}, "condition": "Certified - Refurbished",
        "itemWebUrl": "https://www.ebay.com/itm/1", "image": {"imageUrl": "https://i.ebayimg.com/1.jpg"}, "seller": {"username": "shop"},
        "shippingOptions": [{"shippingCost": {"value": "25.50", "currency": "USD"}, "maxEstimatedDeliveryDate": "2099-01-01T00:00:00.000Z"}]},
        {"itemId": "2", "title": "No price", "itemWebUrl": "x"}]})
    item, = apis.Ebay().search("iphone 15")
    assert (item.price, item.shipping, item.condition, item.in_stock) == (499, 25.5, "Refurbished", True) and item.delivery_max > 100


def test_aliexpress(monkeypatch):
    sent = {}

    def call(method, url, data):
        sent.update(data)
        return {"aliexpress_affiliate_product_query_response": {"resp_result": {"resp_code": 200, "result": {"products": {"product": [{
            "product_id": 7, "product_title": "QCY T13", "target_sale_price": "15.20", "target_sale_price_currency": "USD",
            "target_original_price": "30.00", "product_detail_url": "https://a/7", "evaluate_rate": "96.0%"}]}}}}}
    monkeypatch.setattr(apis, "request_json", call)
    monkeypatch.setattr(apis.get_settings(), "aliexpress_app_secret", "s")
    item, = apis.AliExpress().search("qcy")
    assert (item.price, item.old_price, item.rating, item.shipping) == (15.2, 30, 4.8, None) and len(sent["sign"]) == 64


def test_amazon(monkeypatch):
    monkeypatch.setattr(apis, "oauth_token", lambda *a: "t")
    monkeypatch.setattr(apis, "request_json", lambda *a, **k: {"searchResult": {"items": [{
        "asin": "B0", "detailPageURL": "https://www.amazon.com/dp/B0", "itemInfo": {"title": {"displayValue": "JBL Wave"}},
        "offersV2": {"listings": [{"price": {"money": {"amount": 39.95, "currency": "USD"}}, "availability": {"type": "IN_STOCK"}}]}}]}})
    item, = apis.Amazon().search("jbl")
    assert (item.price, item.currency, item.in_stock) == (39.95, "USD", True)


def test_feed():
    rows = apis.parse_feed("id,title,link,price,sale_price,image link,availability\n1,Phone,https://d/1,\"10,000\",\"9,000\",https://i,in stock\n2,NoPrice,https://d/2,,,,\n")
    assert [(r.price, r.old_price, r.in_stock) for r in rows] == [(9000, 10000, True)]
