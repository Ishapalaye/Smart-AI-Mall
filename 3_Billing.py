# PAGE: Billing counter
# Flow: cart (from Inventory) -> scan face -> old customer = use ID / new customer = register -> bill preview -> SAVE BILL
import hashlib
import json
from datetime import datetime
import mysql.connector
import streamlit as st
import streamlit.components.v1 as components
from face_utils import get_embedding, find_customer
from db import fetch_df, get_connection
from ui import (apply_theme, hero, init_state, section, stepper, change_qty, remove_item, clear_cart,
                receipt_html, receipt_document, find_page)

apply_theme("Billing", "🧾")
init_state()
ss = st.session_state
hero("Billing Counter", "Scan the customer's face, check the bill, then save it.", "🧾", small=True)


# ------------------------------------------------------------ helpers
def reset_customer():
    ss.bill_customer = None
    ss.scan_hash = None
    ss.scan_emb = None      # FIX 1: forget the old face scan completely
    ss.scan_found = None


def save_bill(cust, cart, payment):
    """One database transaction: (new customer) + bill + bill items + stock update."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        for pid, it in cart.items():                       # 1. stock check
            cur.execute("SELECT stock FROM products WHERE product_id=%s FOR UPDATE", (pid,))
            row = cur.fetchone()
            if row is None or row[0] < it["qty"]:
                raise ValueError(f"Not enough stock for {it['name']}")

        cid = cust["customer_id"]
        if cust["is_new"]:                                  # 2. NEW customer -> new row in customers
            cur.execute("""INSERT INTO customers (name, mobile, email, age, city, face_embedding)
                           VALUES (%s,%s,%s,%s,%s,%s)""",
                        (cust["name"], cust["mobile"], cust["email"], cust["age"], cust["city"],
                         json.dumps(cust["embedding"])))
            cid = cur.lastrowid
            cur.execute("INSERT INTO visits (customer_id) VALUES (%s)", (cid,))

        total = sum(i["price"] * i["qty"] for i in cart.values())      # 3. bill for NEW or OLD customer
        cur.execute("INSERT INTO bills (customer_id, total_amount) VALUES (%s,%s)", (cid, total))
        bill_id = cur.lastrowid
        for pid, it in cart.items():                        # 4. items + stock reduce
            cur.execute("INSERT INTO bill_items (bill_id, product_id, quantity, price) VALUES (%s,%s,%s,%s)",
                        (bill_id, pid, it["qty"], it["price"]))
            cur.execute("UPDATE products SET stock = stock - %s WHERE product_id=%s", (it["qty"], pid))
        cur.execute("SELECT bill_date FROM bills WHERE bill_id=%s", (bill_id,))
        when = cur.fetchone()[0]
        conn.commit()
        return bill_id, cid, when
    except mysql.connector.IntegrityError:
        conn.rollback()
        raise ValueError("This mobile number is already registered. Use the 'Mobile number' tab.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ------------------------------------------------------------ FIX 2: forget the OLD receipt when a NEW bill starts
# save_bill empties the cart. So "old receipt + items in cart" means a new person is shopping now.
if ss.last_receipt and ss.cart:
    ss.last_receipt = None

# ------------------------------------------------------------ AFTER SAVE: show final bill
if ss.last_receipt:
    r = ss.last_receipt
    st.success(f"✅ Bill #{r['bill_id']} saved for {r['name']}. Stock updated.")
    a, b = st.columns([1.3, 1], gap="large")
    with a:
        components.html(receipt_document(r["html"], print_button=True), height=r["height"], scrolling=True)
    with b:
        st.download_button("⬇️ Download bill (HTML)", data=receipt_document(r["html"]),
                           file_name=f"bill_{r['bill_id']}.html", mime="text/html", use_container_width=True)
        if st.button("➕ Start new bill", type="primary", use_container_width=True):
            ss.last_receipt = None
            st.switch_page(find_page("inventory"))
    st.stop()

# ------------------------------------------------------------ EMPTY CART
if not ss.cart:
    st.info("The bill is empty. Open the Inventory page and tap 🛒 Add on products.")
    if st.button("🏬 Go to Inventory", type="primary"):
        st.switch_page(find_page("inventory"))
    st.stop()

cust = ss.bill_customer
stepper(2 if cust else 1)
left, right = st.columns([1.05, 1], gap="large")

# ------------------------------------------------------------ LEFT: customer + items
with left:
    section("👤 Customer")
    with st.container(border=True):
        if cust:
            initial = cust["name"][:1].upper() or "?"
            if cust["is_new"]:
                st.markdown(f'<div class="cust new"><div class="avatar">{initial}</div><div><b>{cust["name"]}</b>'
                            f'<small>🆕 New customer · will be registered when you save the bill</small>'
                            f'<small>📱 {cust["mobile"]}</small></div></div>', unsafe_allow_html=True)
            else:
                s = fetch_df("SELECT COUNT(*) AS n, COALESCE(SUM(total_amount),0) AS s FROM bills WHERE customer_id=%s",
                             (cust["customer_id"],))
                st.markdown(f'<div class="cust"><div class="avatar">{initial}</div><div><b>{cust["name"]}</b>'
                            f'<small>✅ Already registered · ID {cust["customer_id"]} · 📱 {cust["mobile"]}</small>'
                            f'<small>{int(s["n"][0])} earlier bills · ₹{float(s["s"][0]):,.0f} spent</small></div></div>',
                            unsafe_allow_html=True)
            st.button("🔄 Change customer", on_click=reset_customer)
        else:
            tab_face, tab_mobile = st.tabs(["📷 Scan face", "📱 Mobile number"])
            with tab_face:
                photo = st.camera_input("Scan customer face", key="bill_cam", label_visibility="collapsed")
                if photo:
                    h = hashlib.md5(photo.getvalue()).hexdigest()
                    if ss.get("scan_hash") != h:                       # run face matching once per photo
                        emb = get_embedding(photo.getvalue())
                        found = find_customer(emb) if emb is not None else None
                        ss.scan_hash, ss.scan_emb, ss.scan_found = h, (emb.tolist() if emb is not None else None), found
                    if ss.scan_emb is None:
                        st.error("No face found. Please try again.")
                    elif ss.scan_found:                                # OLD customer
                        f = ss.scan_found
                        ss.bill_customer = {"customer_id": int(f["customer_id"]), "name": f["name"],
                                            "mobile": f["mobile"], "is_new": False}
                        st.rerun()
                    else:                                              # NEW customer
                        st.warning("New customer. Please fill the details.")
                        with st.form("new_customer"):
                            name = st.text_input("Name")
                            mobile = st.text_input("Mobile")
                            email = st.text_input("Email")
                            age = st.number_input("Age", 5, 100, 25)
                            city = st.text_input("City")
                            consent = st.checkbox("Customer agrees to save face data for recognition")
                            ok = st.form_submit_button("✅ Confirm customer", type="primary")
                        if ok:
                            if not consent:
                                st.error("Consent is required.")
                            elif not name.strip() or not mobile.strip():
                                st.error("Name and mobile are required.")
                            elif not fetch_df("SELECT customer_id FROM customers WHERE mobile=%s", (mobile.strip(),)).empty:
                                st.error("This mobile is already registered. Use the 'Mobile number' tab.")
                            else:
                                ss.bill_customer = {"customer_id": None, "name": name.strip(), "mobile": mobile.strip(),
                                                    "email": email.strip(), "age": int(age), "city": city.strip(),
                                                    "embedding": ss.scan_emb, "is_new": True}
                                st.rerun()
            with tab_mobile:
                m = st.text_input("Customer mobile number")
                if st.button("Search customer"):
                    df = fetch_df("SELECT customer_id, name, mobile FROM customers WHERE mobile=%s", (m.strip(),))
                    if df.empty:
                        st.error("Not found. Use 'Scan face' to register a new customer.")
                    else:
                        row = df.iloc[0]
                        ss.bill_customer = {"customer_id": int(row["customer_id"]), "name": row["name"],
                                            "mobile": row["mobile"], "is_new": False}
                        st.rerun()

    section("🛒 Items")
    with st.container(border=True):
        for pid, it in list(ss.cart.items()):
            c1, c2, c3, c4 = st.columns([4, 1, 1, 1])
            c1.markdown(f"**{it['name']}**  \n₹{it['price']:,.0f} × {it['qty']} = ₹{it['price'] * it['qty']:,.0f}")
            c2.button("➖", key=f"m{pid}", on_click=change_qty, args=(pid, -1))
            c3.button("➕", key=f"p{pid}", on_click=change_qty, args=(pid, 1))
            c4.button("🗑️", key=f"d{pid}", on_click=remove_item, args=(pid,))
        b1, b2 = st.columns(2)
        if b1.button("➕ Add more items", use_container_width=True):
            st.switch_page(find_page("inventory"))
        b2.button("Clear cart", on_click=clear_cart, use_container_width=True)

# ------------------------------------------------------------ RIGHT: bill preview + save
with right:
    section("🧾 Bill")
    payment = st.radio("Payment mode", ["Cash", "UPI", "Card"], horizontal=True)
    next_no = int(fetch_df("SELECT COALESCE(MAX(bill_id),0)+1 AS n FROM bills")["n"][0])
    items = list(ss.cart.values())
    st.markdown(receipt_html(
        bill_no=next_no, when=datetime.now(),
        cust_name=cust["name"] if cust else "-",
        cust_id=("NEW" if cust["is_new"] else cust["customer_id"]) if cust else "-",
        mobile=cust["mobile"] if cust else "-",
        items=items, payment=payment, draft=True), unsafe_allow_html=True)

    if not cust:
        st.warning("Scan the customer's face (or search mobile) to continue.")
    if st.button("💾 Save Bill", type="primary", disabled=not cust, use_container_width=True):
        try:
            bill_id, cid, when = save_bill(cust, ss.cart, payment)
            html = receipt_html(bill_id, when, cust["name"], cid, cust["mobile"], items, payment)
            ss.last_receipt = {"bill_id": bill_id, "name": cust["name"], "html": html,
                               "height": 640 + 26 * len(items)}
            ss.cart = {}
            ss.bill_customer = None
            ss.scan_hash = None
            ss.scan_emb = None      # FIX 3: clear the face scan after saving
            ss.scan_found = None
            st.rerun()
        except Exception as e:
            st.error(f"Bill not saved: {e}")