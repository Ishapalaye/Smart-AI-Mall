import streamlit as st


def init_cart():
    if "shop_cart" not in st.session_state:
        st.session_state.shop_cart = {}      # {product_id: quantity}


def add_to_cart(product_id, qty=1):
    init_cart()
    st.session_state.shop_cart[product_id] = st.session_state.shop_cart.get(product_id, 0) + qty


def cart_count():
    init_cart()
    return sum(st.session_state.shop_cart.values())


def sidebar_cart():
    """Cart box in the sidebar. Call at the END of each page."""
    init_cart()
    with st.sidebar:
        st.divider()
        st.subheader("🛒 Current Bill")
        st.write(f"Items: **{cart_count()}**")

        if st.button("🧾 Generate Bill", type="primary",
                     disabled=cart_count() == 0, key="gen_bill_btn"):
                st.switch_page(find_page("billing"))
                
        if st.button("Clear cart", key="clear_cart_btn"):
            st.session_state.shop_cart = {}
            st.rerun()