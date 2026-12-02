import base64
import html
import mimetypes
import os
import re
from functools import lru_cache

ROOT = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(ROOT, "images")   # put product photos here (Step 5)

# word in product name -> emoji (used when there is no photo)
NAME_EMOJI = [
    ("milk", "🥛"), ("bread", "🍞"), ("butter", "🧈"), ("egg", "🥚"), ("rice", "🍚"), ("dal", "🫘"),
    ("oil", "🫒"), ("chips", "🍟"), ("cold drink", "🥤"), ("cola", "🥤"), ("juice", "🧃"),
    ("biscuit", "🍪"), ("cookie", "🍪"), ("chocolate", "🍫"), ("shampoo", "🧴"), ("soap", "🧼"),
    ("toothpaste", "🪥"), ("cream", "🧴"), ("t-shirt", "👕"), ("shirt", "👕"), ("jacket", "🧥"),
    ("jeans", "👖"), ("shoe", "👟"), ("notebook", "📓"), ("pen", "🖊️"), ("headphone", "🎧"),
    ("charger", "🔌"), ("phone", "📱"), ("laptop", "💻"), ("watch", "⌚"), ("tea", "🍵"),
    ("coffee", "☕"), ("sugar", "🍬"), ("salt", "🧂"), ("apple", "🍎"), ("banana", "🍌"),
    ("water", "💧"), ("noodle", "🍜"), ("cheese", "🧀"),
]
CATEGORY_EMOJI = {
    "snacks": "🍿", "grocery": "🛒", "beverages": "🥤", "personal care": "🧴", "electronics": "🔌",
    "clothing": "👕", "stationery": "📓", "dairy": "🥛", "bakery": "🍞",
}
TILES = ["#fff4d6", "#e6f6ea", "#e8f0ff", "#ffe9e6", "#f1e9ff", "#e4f7f7", "#fdeaf3", "#eef3d9"]
KNOWN_TILES = {
    "grocery": "#e6f6ea", "snacks": "#fff4d6", "beverages": "#e4f7f7", "personal care": "#f1e9ff",
    "electronics": "#e8f0ff", "clothing": "#fdeaf3", "stationery": "#eef3d9", "dairy": "#e8f0ff",
    "bakery": "#ffe9e6",
}


def emoji_for(name, category):
    n = str(name).lower()
    for word, emo in NAME_EMOJI:
        if word in n:
            return emo
    return CATEGORY_EMOJI.get(str(category).lower(), "📦")


def tile_colour(category):
    key = str(category).lower()
    if key in KNOWN_TILES:
        return KNOWN_TILES[key]
    return TILES[sum(ord(c) for c in key) % len(TILES)]


def money(x):
    x = float(x)
    return f"₹{x:,.0f}" if x == int(x) else f"₹{x:,.2f}"


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


@lru_cache(maxsize=512)
def _local_image(name):
    """images/cooking_oil_1l.png  for product 'Cooking Oil 1L'"""
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        path = os.path.join(IMAGE_DIR, _slug(name) + ext)
        if os.path.isfile(path):
            mime = mimetypes.guess_type(path)[0] or "image/png"
            with open(path, "rb") as f:
                return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"
    return None


def stock_state(stock, low_limit):
    if stock <= 0:
        return "out"
    if stock <= low_limit:
        return "low"
    return "ok"


def product_card_html(row, low_limit, max_stock):
    name = html.escape(str(row["name"]))
    category = html.escape(str(row.get("category", "")))
    stock = int(row["stock"])
    state = stock_state(stock, low_limit)

    src = _local_image(row["name"])
    if src:
        picture = f'<img src="{src}" alt="{name}">'
    else:
        picture = f'<span class="pc-emoji">{emoji_for(row["name"], category)}</span>'

    badge = {"out": '<span class="pc-badge b-out">Out of stock</span>',
             "low": f'<span class="pc-badge b-low">Only {stock} left</span>',
             "ok": ""}[state]
    stock_text = "Out of stock" if state == "out" else f"{stock} in stock"
    pct = 0 if stock <= 0 or max_stock <= 0 else max(4, min(100, round(stock / max_stock * 100)))

    return (
        f'<div class="pc pc-{state}">'
        f'<div class="pc-img" style="background:{tile_colour(category)}">{picture}{badge}</div>'
        f'<div class="pc-body">'
        f'<div class="pc-name" title="{name}">{name}</div>'
        f'<div class="pc-meta">{category}</div>'
        f'<div class="pc-bar"><span class="s-{state}" style="width:{pct}%"></span></div>'
        f'<div class="pc-foot"><div class="pc-price">{money(row["price"])}</div>'
        f'<div class="pc-stock t-{state}">{stock_text}</div></div>'
        f'</div></div>'
    )


GRID_CSS = """
<style>
.pgrid { display:grid; grid-template-columns:repeat(auto-fill,minmax(172px,1fr)); gap:16px; }
.pc { background:#fff; border:1px solid #eceef2; border-radius:16px; overflow:hidden;
      display:flex; flex-direction:column; transition:transform .15s ease, box-shadow .15s ease; }
.pc:hover { transform:translateY(-4px); box-shadow:0 12px 26px rgba(20,30,50,.12); }
.pc-img { position:relative; height:138px; display:flex; align-items:center; justify-content:center; }
.pc-img img { max-width:78%; max-height:78%; object-fit:contain; }
.pc-emoji { font-size:66px; filter:drop-shadow(0 6px 8px rgba(0,0,0,.12)); }
.pc-badge { position:absolute; top:10px; left:10px; font-size:11px; font-weight:700; padding:3px 9px;
            border-radius:999px; color:#fff; }
.b-low { background:#f08c00; } .b-out { background:#e03131; }
.pc-body { padding:12px 14px 14px; display:flex; flex-direction:column; gap:4px; flex:1; }
.pc-name { font-weight:700; font-size:14.5px; color:#1f2430; line-height:1.25;
           white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.pc-meta { font-size:12px; color:#6b7280; min-height:16px; }
.pc-bar { height:5px; background:#eef0f3; border-radius:999px; overflow:hidden; margin:6px 0 4px; }
.pc-bar span { display:block; height:100%; border-radius:999px; }
.s-ok { background:#0c831f; } .s-low { background:#f08c00; } .s-out { background:#e03131; }
.pc-foot { display:flex; justify-content:space-between; align-items:center; margin-top:auto; }
.pc-price { font-size:17px; font-weight:800; color:#1f2430; }
.pc-stock { font-size:11.5px; font-weight:700; padding:3px 8px; border-radius:8px; }
.t-ok { background:#e6f6ea; color:#0c831f; } .t-low { background:#fff1db; color:#b86e00; }
.t-out { background:#ffe3e3; color:#c92a2a; }
.pc-out .pc-img { filter:grayscale(1); opacity:.6; }
.pc-out .pc-name, .pc-out .pc-price { color:#9aa0aa; }
</style>
"""


def product_grid_html(df, low_limit):
    """df needs columns: name, category, price, stock"""
    if df.empty:
        return "<p>No products match your search.</p>"
    max_stock = int(df["stock"].max())
    cards = "".join(product_card_html(r, low_limit, max_stock) for _, r in df.iterrows())
    return GRID_CSS + f'<div class="pgrid">{cards}</div>'