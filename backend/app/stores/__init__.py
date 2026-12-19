from functools import lru_cache

from ..config import get_settings
from .apis import AliExpress, Amazon, Daraz, Ebay, WooCommerce
from .base import Item, Store, StoreError
from .shops import SHOPS, CategoryShop

# Shown on the "More Stores" page. Nothing is connected for these yet.
PLANNED = [
    {"id": "walmart", "name": "Walmart", "country": "International", "site": "https://www.walmart.com"},
    {"id": "alibaba", "name": "Alibaba", "country": "International", "site": "https://www.alibaba.com"},
]


@lru_cache
def all_stores() -> dict[str, Store]:
    stores = [*(shop() for shop in SHOPS), Daraz(), Amazon(), Ebay(), AliExpress()]
    for entry in get_settings().woocommerce_stores.split(","):
        name, _, site = entry.strip().partition("|")
        if name and site.startswith("https://"):
            stores.append(WooCommerce(name.strip(), site.strip()))
    return {s.id: s for s in stores}


__all__ = ["Item", "Store", "StoreError", "CategoryShop", "all_stores", "PLANNED"]
