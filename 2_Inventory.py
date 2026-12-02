# PAGE: Inventory = online-store style page. Tap "Add" on a product -> it goes to "Current Bill" in the sidebar.
import streamlit as st
from db import fetch_df, execute
from ui import (apply_theme, hero, kpis, init_state, sidebar_cart, product_card, category_filter,
                add_to_cart, save_product_image)

apply_theme("Inventory", "📦")
init_state()
ss = st.session_state

if ss.get("flash"):
    st.success(ss.pop("flash"))

hero("Inventory", "All products, prices and stock levels at a glance.", "📦")

products = fetch_df("SELECT product_id, name, category, price, stock FROM products ORDER BY name")
limit = st.sidebar.number_input("Low stock limit", 1, 1000, 20)
sidebar_cart()

has_data = not products.empty
if has_data:
    low = products[products["stock"] <= limit]
    kpis([("Products", f"{len(products):,}"),
          ("Units in stock", f"{int(products['stock'].sum()):,}"),
          ("Low stock items", f"{len(low):,}"),
          ("Stock value", f"₹{(products['price'] * products['stock']).sum():,.0f}")])

t_store, t_table, t_low, t_manage = st.tabs(["🏬 Store view", "📋 Table view", "⚠️ Low stock", "➕ Manage"])

# ------------------------------------------------ STORE VIEW
with t_store:
    if not has_data:
        st.info("No products yet. Open the Manage tab and add your first product.")
    else:
        q = st.text_input("Search", placeholder="🔍  Search for milk, chips, headphones ...",
                          label_visibility="collapsed")
        cats = ["All"] + sorted(products["category"].dropna().unique().tolist())
        cat = category_filter(cats)
        view = products
        if cat != "All":
            view = view[view["category"] == cat]
        if q:
            view = view[view["name"].str.contains(q, case=False, na=False)]
        st.caption(f"{len(view)} product(s)")

        stock_max = max(int(products["stock"].max()), 1)
        COLS = 4
        for i in range(0, len(view), COLS):
            cols = st.columns(COLS)
            for col, (_, r) in zip(cols, view.iloc[i:i + COLS].iterrows()):
                pid, stock = int(r["product_id"]), int(r["stock"])
                with col:
                    with st.container(border=True):
                        st.markdown(product_card(r, stock_max, limit), unsafe_allow_html=True)
                        in_bill = ss.cart.get(pid, {}).get("qty", 0)
                        st.button(f"🛒 Add  ({in_bill} in bill)" if in_bill else "🛒 Add",
                                  key=f"add_{pid}", on_click=add_to_cart,
                                  args=(pid, r["name"], float(r["price"]), stock),
                                  disabled=stock <= 0, use_container_width=True)

# ------------------------------------------------ TABLE VIEW
with t_table:
    if has_data:
        st.dataframe(
            products, use_container_width=True, hide_index=True,
            column_config={
                "product_id": "ID", "name": "Product", "category": "Category",
                "price": st.column_config.NumberColumn("Price", format="₹%.0f"),
                "stock": st.column_config.ProgressColumn("Stock", min_value=0,
                                                         max_value=int(products["stock"].max()), format="%d"),
            })

# ------------------------------------------------ LOW STOCK
with t_low:
    if has_data:
        if low.empty:
            st.success("All products have enough stock. 👍")
        else:
            st.error(f"⚠️ {len(low)} product(s) are at or below {limit} units.")
            st.dataframe(low, use_container_width=True, hide_index=True)
            add_qty = st.number_input("Restock all these items by", 1, 100000, 100)
            if st.button("🔄 Restock all low-stock items"):
                execute("UPDATE products SET stock = stock + %s WHERE stock <= %s", (add_qty, limit))
                ss["flash"] = f"Added {add_qty} units to {len(low)} product(s)."
                st.rerun()

# ------------------------------------------------ MANAGE
with t_manage:
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.subheader("➕ Add new product")
        with st.form("add_product", clear_on_submit=True):
            name = st.text_input("Product name")
            category = st.text_input("Category (e.g. Grocery, Snacks)")
            price = st.number_input("Price (₹)", 1.0, 1000000.0, 100.0)
            stock = st.number_input("Opening stock", 0, 100000, 50)
            photo = st.file_uploader("Product photo (optional)", type=["png", "jpg", "jpeg", "webp"])
            if st.form_submit_button("Add product", type="primary"):
                if not name.strip():
                    st.error("Product name is required.")
                else:
                    try:
                        execute("INSERT INTO products (name, category, price, stock) VALUES (%s,%s,%s,%s)",
                                (name.strip(), category.strip() or "Other", price, stock))
                        if photo:
                            save_product_image(name.strip(), photo)
                        ss["flash"] = f"Product '{name.strip()}' added."
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not add: {e}")
    with c2:
        if has_data:
            st.subheader("🖼️ Change product photo")
            with st.form("photo_form", clear_on_submit=True):
                pname = st.selectbox("Product", products["name"].tolist())
                pphoto = st.file_uploader("New photo", type=["png", "jpg", "jpeg", "webp"], key="pp")
                if st.form_submit_button("Save photo") and pphoto:
                    save_product_image(pname, pphoto)
                    ss["flash"] = f"Photo saved for {pname}."
                    st.rerun()

            st.subheader("🔄 Restock one product")
            with st.form("restock", clear_on_submit=True):
                rname = st.selectbox("Product ", products["name"].tolist())
                add = st.number_input("Add quantity", 1, 100000, 50)
                if st.form_submit_button("Add stock"):
                    execute("UPDATE products SET stock = stock + %s WHERE name=%s", (add, rname))
                    ss["flash"] = f"Added {add} units to {rname}."
                    st.rerun()