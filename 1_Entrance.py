import json
import hashlib
import streamlit as st
import mysql.connector
from face_utils import get_embedding, find_customer
from db import get_connection

st.title("📷 Mall Entrance")

photo = st.camera_input("Look at the camera")

if photo:
    img_bytes = photo.getvalue()
    photo_id = hashlib.md5(img_bytes).hexdigest()   # avoid saving the same visit twice
    emb = get_embedding(img_bytes)

    if emb is None:
        st.error("No face found. Please try again.")
    else:
        customer = find_customer(emb)

        # ---------- OLD CUSTOMER ----------
        if customer:
            st.success(f"Welcome back, {customer['name']}! You are already registered.")
            if st.session_state.get("last_visit_photo") != photo_id:
                conn = get_connection()
                cur = conn.cursor()
                cur.execute("INSERT INTO visits (customer_id) VALUES (%s)",
                            (customer["customer_id"],))
                conn.commit()
                conn.close()
                st.session_state["last_visit_photo"] = photo_id
            st.info("You can enter the mall 🚪")

        # ---------- NEW CUSTOMER ----------
        else:
            st.warning("New customer. Please register.")
            with st.form("register_form"):
                name = st.text_input("Name")
                mobile = st.text_input("Mobile")
                email = st.text_input("Email")
                age = st.number_input("Age", 5, 100, 25)
                city = st.text_input("City")
                consent = st.checkbox("I agree to save my face data for recognition")
                submit = st.form_submit_button("Register")

            if submit:
                if not consent:
                    st.error("Consent is required.")
                elif not name or not mobile:
                    st.error("Name and mobile are required.")
                else:
                    try:
                        conn = get_connection()
                        cur = conn.cursor()
                        cur.execute(
                            """INSERT INTO customers
                               (name, mobile, email, age, city, face_embedding)
                               VALUES (%s,%s,%s,%s,%s,%s)""",
                            (name, mobile, email, age, city, json.dumps(emb.tolist())))
                        new_id = cur.lastrowid
                        cur.execute("INSERT INTO visits (customer_id) VALUES (%s)", (new_id,))
                        conn.commit()
                        conn.close()
                        st.session_state["last_visit_photo"] = photo_id
                        st.success(f"Registered! Your Customer ID is {new_id}. You can enter the mall 🚪")
                    except mysql.connector.IntegrityError:
                        st.error("This mobile number is already registered.")