"""Small copies of the page structure Star Tech uses, for tests only."""


def box(name, slug, price, old=None, lines=(), button="Buy Now", label=""):
    save = f'<div class="marks"><span class="mark">Save: {old - price:,}৳</span></div>' if old else ""
    cost = (f'<span class="price-new">{price:,}৳</span> <span class="price-old">{old:,}৳</span>' if old else f"<span>{price:,}৳</span>") \
        if isinstance(price, int) else f"<span>{price}</span>"
    url = f"https://www.startech.com.bd/{slug}"
    return f"""<div class="p-item"><div class="p-item-inner">{save}{label}
      <div class="p-item-img"><a href="{url}"><img src="https://www.startech.com.bd/image/cache/catalog/{slug}-228x228.webp" alt="x"></a></div>
      <div class="p-item-details"><h4 class="p-item-name"><a href="{url}">{name}</a></h4>
      <div class="short-description"><ul>{''.join(f'<li>{x}</li>' for x in lines)}</ul></div>
      <div class="p-item-price">{cost}</div>
      <div class="actions"><span class="btn">{button}</span><span>Add to Compare</span></div></div></div></div>"""


def category(*boxes):
    return f'<html><body><h4>Support</h4><div class="main-content">{"".join(boxes)}</div></body></html>'


PRODUCT = """<html><body><h1>Redmi A7</h1>
<a href="https://www.startech.com.bd/image/cache/catalog/mobile/a7-black-500x500.webp"><img src="x"></a>
<a href="https://www.startech.com.bd/image/cache/catalog/mobile/a7-blue-500x500.webp"><img src="x"></a>
<table><tr><td>Price:</td><td><ins>{price}৳</ins><del>16,999৳</del></td></tr><tr><td>Regular Price:</td><td>16,999৳</td></tr>
<tr><td>Status:</td><td>{status}</td></tr><tr><td>Product Code:</td><td>49605</td></tr><tr><td>Brand:</td><td>XIAOMI</td></tr></table>
<div><h2>Key Features</h2><ul><li>Model: Redmi A7</li><li>Display: 6.88" HD+ 120Hz</li><li>View More Info</li></ul></div>
<table><tr><td colspan="2">Display</td></tr><tr><td>Size</td><td>6.88 inches</td></tr><tr><td>Internal Storage</td><td>64GB</td></tr></table>
<h2>Reviews (1)</h2><span>5 out of 5</span></body></html>"""


# --- Other shops: the structure seen on their real pages (December 2026) ---

def applegadgets(*rows):
    cards = "".join(f"""<article><a href="/product/{slug}"><figure><img alt="{name}" src="https://adminapi.applegadgetsbd.com/{slug}.png"></figure><p>{name}</p></a>
      <div><div><span>৳ {price:,}</span>{f'<div><span><del>৳{old:,}</del></span><p>৳ {old - price:,} OFF</p></div>' if old else ''}</div></div>
      <div><button>{button}</button></div></article>""" for name, slug, price, old, button in rows)
    table = "".join(f'<tr><td><a href="/product/{r[1]}">{r[0]}</a></td><td>{r[2]}</td></tr>' for r in rows)
    return f"<html><body><p>Prices range from BDT 77,500 to BDT 315,999</p><main><div>{cards}</div><table>{table}</table></main></body></html>"


def lakh(n):      # 254999 -> 2,54,999
    head, tail = str(n)[:-3], str(n)[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join([*parts, tail])


def gadgetandgear(*rows):
    cards = "".join(f"""<a href="/product/{slug}"><div><div><img alt="{name}" src="data:image/gif;base64,R0" srcset="https://cdn.gg/{slug}-1.webp 1x, https://cdn.gg/{slug}-2.webp 2x"></div>
      <div><button>Apple</button><h4>{name}</h4>{f'<div>SAVE ৳ {old - price}</div>' if old else ''}
      <p>{f'<span>Tk. {lakh(price)}</span><span>Tk. {lakh(old)}</span>' if price else 'TBA !'}</p><span>(5.0)</span></div><div>{'Buy Now' if price else 'Out Of Stock!'}</div></div></a>"""
                    for name, slug, price, old in rows)
    links = "".join(f'<a href="/product/{r[1]}">{r[0]}<span>TK. {r[2]}</span></a>' for r in rows)
    return f"<html><body><div>{cards}</div><div><p>Price in BD</p>{links}</div></body></html>"


def techland(*rows):
    return "<html><body><div>" + "".join(f"""<div><div><span>Save: ৳{old - price}</span><a href="https://www.techlandbd.com/{slug}" aria-label="View {name}"><img src="https://www.techlandbd.com/cache/{slug}.webp"></a></div>
      <a href="https://www.techlandbd.com/{slug}"><h2>{name}</h2></a><ul><li><span>Driver: 13mm</span></li><li><span>Bluetooth 5.4, IP54</span></li></ul>
      <div><span>৳{price:,}</span><span><del>৳{old:,}</del></span></div><button>Add to Cart</button></div>""" for name, slug, price, old in rows) + "</div></body></html>"


def skyland(*rows):
    return "<html><body><div>" + "".join(f"""<div><div><span>Save: {old - price}৳</span><a href="https://www.skyland.com.bd/{slug}"><img src="https://www.skyland.com.bd/image/{slug}.webp"></a></div>
      <div><h4><a href="https://www.skyland.com.bd/{slug}">{name}</a></h4><ul><li>RAM: 16GB, Storage: 512GB SSD</li></ul><p><span>{price:,}৳</span><span><del>{old:,}৳</del></span></p><p>{stock}</p></div></div>""" for name, slug, price, old, stock in rows) + "</div></body></html>"
