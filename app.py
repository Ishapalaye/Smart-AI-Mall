import streamlit as st
from db import fetch_df
from cart import init_cart, sidebar_cart

st.set_page_config(page_title="Smart AI Mall", page_icon="🛍️", layout="wide")

init_cart()
sidebar_cart()

st.title("🛍️ Smart AI Mall")
st.write("Face-based customer recognition, billing, inventory and ML prediction.")

try:
    c = fetch_df("SELECT COUNT(*) AS n FROM customers")["n"][0]
    v = fetch_df("SELECT COUNT(*) AS n FROM visits WHERE DATE(entry_time)=CURDATE()")["n"][0]
    b = fetch_df("SELECT COUNT(*) AS n, COALESCE(SUM(total_amount),0) AS s "
                 "FROM bills WHERE DATE(bill_date)=CURDATE()")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total customers", int(c))
    col2.metric("Visitors today", int(v))
    col3.metric("Bills today", int(b["n"][0]))
    col4.metric("Sales today (₹)", f"{float(b['s'][0]):,.0f}")
except Exception as e:
    st.error(f"Database not connected. Check db.py. ({e})")

st.info("Flow: Entrance → Inventory (Add to bill) → Generate Bill → Billing → Dashboard → Prediction")