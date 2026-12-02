# ui.py : shared look + cart + product card + bill receipt (used by Inventory and Billing pages)
import base64
import re
from html import escape
from pathlib import Path
import streamlit as st

# ======== EDIT THESE: shop details printed on the bill ========
STORE = {
    "name": "SMART AI MALL",
    "address": "Shop 12, City Centre, Pimpri, Pune - 411018",
    "phone": "020-12345678",
    "gstin": "27ABCDE1234F1Z5",
    "gst_percent": 5,          # prices are treated as GST-inclusive
}

ROOT = Path(__file__).parent
PROD_DIR = ROOT / "assets" / "products"
PROD_DIR.mkdir(parents=True, exist_ok=True)
EXTS = ("png", "jpg", "jpeg", "webp")
MIME = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}

CATEGORY_STYLE = {   # emoji + soft background colour (used when no photo is available)
    "Grocery": ("🛒", "#E8F5E9"), "Snacks": ("🍿", "#FFF3E0"), "Beverages": ("🥤", "#E3F2FD"),
    "Clothing": ("👕", "#F3E5F5"), "Electronics": ("🎧", "#E8EAF6"), "Personal Care": ("🧴", "#FCE4EC"),
    "Stationery": ("✏️", "#FFFDE7"), "Home": ("🏠", "#EFEBE9"),
}
PRODUCT_EMOJI = {
    "Bread": "🍞", "Butter": "🧈", "Milk 1L": "🥛", "Rice 5kg": "🍚", "Cooking Oil 1L": "🫒",
    "Sugar 1kg": "🍬", "Biscuits": "🍪", "Chips": "🥔", "Chocolate": "🍫", "Cold Drink": "🥤",
    "Juice": "🧃", "Packaged Water": "💧", "Tea Powder": "🍵", "T-Shirt": "👕", "Jeans": "👖",
    "Kurta": "👘", "Saree": "🥻", "Jacket": "🧥", "Headphones": "🎧", "Phone Charger": "🔌",
    "Power Bank": "🔋", "Smart Watch": "⌚", "Shampoo": "🧴", "Soap": "🧼", "Toothpaste": "🪥",
    "Face Cream": "🧴", "Notebook": "📓", "Pen Pack": "🖊️", "Water Bottle": "🍶", "Lunch Box": "🍱",
}

# ---------------------------------------------------------------- product images
def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


def product_image_path(name):
    for ext in EXTS:
        p = PROD_DIR / f"{slug(name)}.{ext}"
        if p.exists():
            return p
    return None


def save_product_image(name, uploaded_file):
    ext = Path(uploaded_file.name).suffix.lower().lstrip(".")
    ext = ext if ext in EXTS else "png"
    for e in EXTS:                       # remove the old image
        old = PROD_DIR / f"{slug(name)}.{e}"
        if old.exists():
            old.unlink()
    (PROD_DIR / f"{slug(name)}.{ext}").write_bytes(uploaded_file.getvalue())


@st.cache_data(show_spinner=False)
def _data_uri(path_str, mtime):
    ext = path_str.rsplit(".", 1)[-1].lower()
    return f"data:{MIME.get(ext, 'image/png')};base64," + base64.b64encode(Path(path_str).read_bytes()).decode()


def data_uri(path):
    return _data_uri(str(path), path.stat().st_mtime)

# ---------------------------------------------------------------- CSS
RECEIPT_CSS = """
.receipt{background:#fff;font-family:'Courier New',monospace;color:#111;max-width:430px;margin:0 auto;padding:22px 20px;
border:1px solid #E5E7EB;border-radius:6px;box-shadow:0 8px 24px rgba(0,0,0,.08);font-size:13px;position:relative}
.receipt .r-head{text-align:center;line-height:1.5}
.receipt .r-name{font-size:21px;font-weight:800;letter-spacing:3px}
.receipt .r-line{border-top:1px dashed #555;margin:10px 0}
.receipt .r-meta{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;line-height:1.6}
.receipt table{width:100%;border-collapse:collapse;margin-top:4px}
.receipt th{text-align:right;border-bottom:1px dashed #555;padding:4px 0;font-weight:700}
.receipt th:first-child,.receipt td.it{text-align:left}
.receipt td{text-align:right;padding:3px 0;vertical-align:top}
.receipt .r-tot{display:flex;justify-content:space-between;padding:2px 0}
.receipt .r-grand{font-size:17px;font-weight:800;border-top:1px dashed #555;border-bottom:1px dashed #555;padding:7px 0;margin:7px 0}
.receipt .r-foot{text-align:center;margin-top:10px;line-height:1.5}
.receipt .r-bar{height:38px;margin:12px 20px 0;background:repeating-linear-gradient(90deg,#111 0 2px,#fff 2px 4px,#111 4px 5px,#fff 5px 8px)}
.receipt .r-draft{text-align:center;background:#FFF4E0;color:#B45309;font-weight:700;border-radius:6px;padding:4px;margin-bottom:8px;font-family:sans-serif;font-size:12px}
"""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');
html, body, .stApp, .stMarkdown, .stButton button, h1, h2, h3, h4, label, p, input, textarea {font-family:'Poppins',sans-serif;}
.stApp{background:#F4F6F8;}
.block-container{padding-top:1.2rem;padding-bottom:3rem;max-width:1320px;}
header[data-testid="stHeader"]{background:transparent;}
.stAppDeployButton,#MainMenu,footer{display:none !important;}
[data-testid="stSidebar"]{background:#fff;border-right:1px solid #E8ECEF;}
[data-testid="stSidebarNav"] a[aria-current="page"]{background:#E8F5E9;border-radius:12px;font-weight:700;}

.hero{display:flex;align-items:center;gap:22px;background:linear-gradient(120deg,#0C831F 0%,#16A12E 100%);border-radius:22px;
padding:26px 34px;color:#fff;margin-bottom:18px;box-shadow:0 10px 28px rgba(12,131,31,.22)}
.hero-ico{width:84px;height:84px;border-radius:22px;background:rgba(255,255,255,.2);display:flex;align-items:center;justify-content:center;font-size:44px;flex-shrink:0}
.hero h1{margin:0;padding:0;font-size:32px;font-weight:800;color:#fff;line-height:1.15}
.hero p{margin:6px 0 0;font-size:15px;color:#fff;opacity:.93}
.hero.small{padding:16px 28px}.hero.small .hero-ico{width:58px;height:58px;font-size:30px;border-radius:16px}.hero.small h1{font-size:25px}

.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin-bottom:18px}
.kpi{background:#fff;border:1px solid #E8ECEF;border-radius:18px;padding:18px 22px}
.kpi-l{color:#6B7280;font-size:14px}.kpi-v{font-size:34px;font-weight:800;color:#111827;line-height:1.2}

.sec{font-size:20px;font-weight:700;color:#111827;margin:6px 0 8px}
.steps{display:flex;gap:10px;margin:4px 0 16px}
.step{flex:1;background:#fff;border:1px solid #E5E7EB;border-radius:14px;padding:10px 14px;font-weight:600;font-size:14px;color:#6B7280}
.step.done{background:#E8F5E9;border-color:#B7E1BE;color:#0C831F}
.step.now{border-color:#0C831F;color:#0C831F;box-shadow:0 0 0 3px rgba(12,131,31,.12)}

div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border:1px solid #E8ECEF;border-radius:18px;}
.pimg{height:150px;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:72px;overflow:hidden}
.pimg img{width:100%;height:100%;object-fit:cover}
.pname{font-weight:700;font-size:16px;margin-top:10px;color:#111827;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pcat{font-size:13px;color:#6B7280;margin-top:2px}
.bar{height:7px;border-radius:99px;background:#EEF0F3;margin:9px 0 8px;overflow:hidden}.bar i{display:block;height:100%;border-radius:99px}
.prow{display:flex;justify-content:space-between;align-items:center}
.pprice{font-weight:800;font-size:19px;color:#111827}
.badge{font-size:12px;font-weight:700;padding:4px 11px;border-radius:999px}
.b-ok{background:#E6F4EA;color:#0C831F}.b-low{background:#FFF4E0;color:#B45309}.b-out{background:#FDE8E8;color:#B91C1C}

.cust{display:flex;align-items:center;gap:14px;background:#F1FAF3;border:1px solid #CDEBD2;border-radius:16px;padding:14px 18px;margin-bottom:10px}
.cust.new{background:#FFFBEA;border-color:#F3E2A0}
.avatar{width:46px;height:46px;border-radius:50%;background:#0C831F;color:#fff;font-weight:800;font-size:20px;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.cust b{font-size:16px}.cust small{color:#4B5563;display:block}

button[data-testid="stBaseButton-primary"], .stButton button[kind="primary"]{background:#0C831F;border:1px solid #0C831F;color:#fff;font-weight:700;border-radius:12px}
button[data-testid="stBaseButton-primary"]:hover{background:#096b19;border-color:#096b19;color:#fff}
button[data-testid="stBaseButton-secondary"]{border-radius:12px;font-weight:600;border:1.5px solid #0C831F;color:#0C831F;background:#fff}
button[data-testid="stBaseButton-secondary"]:hover{background:#E8F5E9;color:#0C831F;border-color:#0C831F}
.stTextInput input{border-radius:12px;}
""" + RECEIPT_CSS + "</style>"


def apply_theme(title="Smart AI Mall", icon="🛍️"):
    try:
        st.set_page_config(page_title=title, page_icon=icon, layout="wide")
    except Exception:
        pass
    st.markdown(CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------- small UI blocks
def hero(title, subtitle, icon="🛍️", small=False):
    st.markdown(f'<div class="hero {"small" if small else ""}"><div class="hero-ico">{icon}</div>'
                f'<div><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div></div>', unsafe_allow_html=True)


def kpis(items):
    """items = [(label, value), ...]"""
    cells = "".join(f'<div class="kpi"><div class="kpi-l">{escape(str(l))}</div><div class="kpi-v">{escape(str(v))}</div></div>'
                    for l, v in items)
    st.markdown(f'<div class="kpis">{cells}</div>', unsafe_allow_html=True)


def section(text):
    st.markdown(f'<div class="sec">{text}</div>', unsafe_allow_html=True)


def stepper(active):
    names = ["🛒 1. Cart", "👤 2. Customer", "💾 3. Save bill"]
    cls = lambda i: "done" if i < active else ("now" if i == active else "")
    st.markdown('<div class="steps">' + "".join(f'<div class="step {cls(i)}">{n}</div>' for i, n in enumerate(names))
                + '</div>', unsafe_allow_html=True)


def category_filter(options, key="cat"):
    if hasattr(st, "pills"):
        sel = st.pills("Category", options, default="All", key=key, label_visibility="collapsed")
        return sel or "All"
    return st.radio("Category", options, horizontal=True, key=key, label_visibility="collapsed")


def product_card(r, stock_max=1000, limit=20):
    """HTML for one product (image, name, category, stock bar, price, badge). r = row with name/category/price/stock"""
    name, cat = str(r["name"]), str(r["category"])
    default_emoji, bg = CATEGORY_STYLE.get(cat, ("📦", "#F3F4F6"))
    img = product_image_path(name)
    inner = f'<img src="{data_uri(img)}">' if img else PRODUCT_EMOJI.get(name, default_emoji)
    stock = int(r["stock"])
    if stock <= 0:
        badge, color = '<span class="badge b-out">Out of stock</span>', "#DC2626"
    elif stock <= limit:
        badge, color = f'<span class="badge b-low">Only {stock} left</span>', "#F59E0B"
    else:
        badge, color = f'<span class="badge b-ok">{stock:,} in stock</span>', "#0C831F"
    pct = max(3, min(100, int(stock / max(stock_max, 1) * 100))) if stock > 0 else 0
    return (f'<div class="pimg" style="background:{bg}">{inner}</div>'
            f'<div class="pname">{escape(name)}</div><div class="pcat">{escape(cat)}</div>'
            f'<div class="bar"><i style="width:{pct}%;background:{color}"></i></div>'
            f'<div class="prow"><span class="pprice">₹{float(r["price"]):,.0f}</span>{badge}</div>')

# ---------------------------------------------------------------- cart (shared by all pages)
def init_state():
    ss = st.session_state
    ss.setdefault("cart", {})              # product_id -> {name, price, qty, stock}
    ss.setdefault("bill_customer", None)
    ss.setdefault("last_receipt", None)


def add_to_cart(pid, name, price, stock):
    cart = st.session_state.cart
    have = cart[pid]["qty"] if pid in cart else 0
    if have + 1 > int(stock):
        st.toast(f"Only {int(stock)} of {name} in stock", icon="⚠️")
        return
    if pid in cart:
        cart[pid]["qty"] += 1
    else:
        cart[pid] = {"name": str(name), "price": float(price), "qty": 1, "stock": int(stock)}
    st.toast(f"{name} added to bill", icon="🛒")


def change_qty(pid, delta):
    it = st.session_state.cart.get(pid)
    if not it:
        return
    n = it["qty"] + delta
    if n <= 0:
        del st.session_state.cart[pid]
    elif n > it["stock"]:
        st.toast("Maximum stock reached", icon="⚠️")
    else:
        it["qty"] = n


def remove_item(pid):
    st.session_state.cart.pop(pid, None)


def clear_cart():
    st.session_state.cart = {}


def cart_total():
    return sum(i["price"] * i["qty"] for i in st.session_state.cart.values())


def find_page(keyword):
    """Return 'pages/<file>' for the page whose file name contains the keyword.
    So the numbers in the file names never matter."""
    for p in sorted((ROOT / "pages").glob("*.py")):
        if keyword.lower() in p.name.lower():
            return f"pages/{p.name}"
    raise FileNotFoundError(f"No file with '{keyword}' in its name inside the pages folder")


def sidebar_cart():
    cart = st.session_state.cart
    with st.sidebar:
        st.divider()
        st.markdown("### 🛒 Current Bill")
        st.write(f"Items: {sum(i['qty'] for i in cart.values())}")
        for it in cart.values():
            st.caption(f"{it['name']} × {it['qty']}  —  ₹{it['price'] * it['qty']:,.0f}")
        if cart:
            st.markdown(f"**Total: ₹{cart_total():,.0f}**")
        if st.button("🧾 Generate Bill", type="primary", disabled=not cart, key="sb_generate"):
            st.switch_page(find_page("billing"))
        st.button("Clear cart", on_click=clear_cart, disabled=not cart, key="sb_clear")

# ---------------------------------------------------------------- receipt (real mall style)
def receipt_html(bill_no, when, cust_name, cust_id, mobile, items, payment, draft=False, cashier="Counter 1"):
    """items = list of dicts: name, price, qty"""
    total = sum(i["price"] * i["qty"] for i in items)
    qty = sum(i["qty"] for i in items)
    g = STORE["gst_percent"]
    gst = total * g / (100 + g)
    rows = "".join(f'<tr><td class="it">{escape(i["name"])}</td><td>{i["qty"]}</td><td>{i["price"]:,.2f}</td>'
                   f'<td>{i["price"] * i["qty"]:,.2f}</td></tr>' for i in items)
    return (
        '<div class="receipt">'
        + ('<div class="r-draft">DRAFT - NOT SAVED YET</div>' if draft else '')
        + f'<div class="r-head"><div class="r-name">{escape(STORE["name"])}</div>'
          f'<div>{escape(STORE["address"])}</div><div>Ph: {escape(STORE["phone"])}</div>'
          f'<div>GSTIN: {escape(STORE["gstin"])}</div><div><b>TAX INVOICE</b></div></div>'
        '<div class="r-line"></div>'
        f'<div class="r-meta"><span>Bill No: <b>{escape(str(bill_no))}</b></span><span>{when:%d-%m-%Y %I:%M %p}</span></div>'
        f'<div class="r-meta"><span>Customer: {escape(str(cust_name))}</span><span>ID: {escape(str(cust_id))}</span></div>'
        f'<div class="r-meta"><span>Mobile: {escape(str(mobile))}</span><span>{escape(cashier)}</span></div>'
        '<div class="r-line"></div>'
        f'<table><tr><th>Item</th><th>Qty</th><th>Rate</th><th>Amount</th></tr>{rows}</table>'
        '<div class="r-line"></div>'
        f'<div class="r-tot"><span>Items: {len(items)}  Qty: {qty}</span><span></span></div>'
        f'<div class="r-tot"><span>Taxable value</span><span>{total - gst:,.2f}</span></div>'
        f'<div class="r-tot"><span>GST @{g}% (included)</span><span>{gst:,.2f}</span></div>'
        f'<div class="r-tot r-grand"><span>GRAND TOTAL</span><span>₹ {total:,.2f}</span></div>'
        f'<div class="r-tot"><span>Payment mode</span><span>{escape(payment)}</span></div>'
        '<div class="r-line"></div>'
        '<div class="r-foot">Thank you for shopping with us!<br>Visit again 😊<br>'
        'Goods once sold will not be taken back.</div>'
        '<div class="r-bar"></div></div>'
    )


def receipt_document(inner_html, print_button=False):
    """Full standalone HTML page (for download / print)."""
    btn = ('<div style="text-align:center;margin:16px"><button onclick="window.print()" style="background:#0C831F;color:#fff;'
           'border:0;border-radius:10px;padding:10px 22px;font-size:15px;font-weight:700;cursor:pointer">'
           '🖨️ Print bill</button></div>') if print_button else ""
    return ("<!doctype html><html><head><meta charset='utf-8'><title>Bill</title><style>"
            "body{margin:0;padding:16px;background:#F3F4F6;font-family:sans-serif}"
            + RECEIPT_CSS +
            "@media print{button{display:none}body{background:#fff}.receipt{box-shadow:none;border:0}}"
            "</style></head><body>" + inner_html + btn + "</body></html>")