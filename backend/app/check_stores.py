"""Checks every store with a real request:  python -m app.check_stores "redmi phone" """
import sys

import httpx

from .fx import URL
from .stores import StoreError, all_stores

if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) or "earbuds"
    print(f'Live check for "{query}"\n')
    for store in all_stores().values():
        if not store.ready():
            print(f"[ OFF  ] {store.name}: {store.setup}")
            continue
        try:
            items = store.search(query)
            print(f"[ {'OK   ' if items else 'EMPTY'}] {store.name}: {len(items)} products")
            for item in items[:3]:
                print(f"          {item.price:>12,.2f} {item.currency}  {item.name[:70]}")
        except StoreError as error:
            print(f"[ ERROR] {store.name}: {error}")
    try:
        print(f"[ OK   ] Exchange rates: 1 USD = {httpx.get(URL, timeout=10).json()['rates']['BDT']} BDT")
    except (httpx.HTTPError, KeyError, ValueError):
        print("[ ERROR] Exchange rates could not be read")
