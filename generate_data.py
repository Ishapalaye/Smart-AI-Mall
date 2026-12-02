# Run:  python generate_data.py --reset
import sys
import json
import random
from datetime import datetime, timedelta
import numpy as np
from faker import Faker
from db import get_connection

random.seed(42)
np.random.seed(42)
fake = Faker("en_IN")

N_CUSTOMERS = 1000
DAYS = 730

# (name, category, price, stock)
PRODUCTS = [
    ("Bread", "Grocery", 40, 500), ("Butter", "Grocery", 55, 400), ("Milk 1L", "Grocery", 60, 600),
    ("Rice 5kg", "Grocery", 350, 300), ("Cooking Oil 1L", "Grocery", 160, 300), ("Sugar 1kg", "Grocery", 48, 400),
    ("Biscuits", "Snacks", 30, 800), ("Chips", "Snacks", 20, 900), ("Chocolate", "Snacks", 50, 700),
    ("Cold Drink", "Beverages", 45, 700), ("Juice", "Beverages", 90, 400), ("Packaged Water", "Beverages", 20, 900),
    ("Tea Powder", "Beverages", 140, 300),
    ("T-Shirt", "Clothing", 499, 250), ("Jeans", "Clothing", 1299, 200), ("Kurta", "Clothing", 999, 200),
    ("Saree", "Clothing", 1799, 120), ("Jacket", "Clothing", 1999, 100),
    ("Headphones", "Electronics", 1499, 120), ("Phone Charger", "Electronics", 599, 200),
    ("Power Bank", "Electronics", 1299, 100), ("Smart Watch", "Electronics", 2999, 60),
    ("Shampoo", "Personal Care", 220, 300), ("Soap", "Personal Care", 40, 600), ("Toothpaste", "Personal Care", 95, 500),
    ("Face Cream", "Personal Care", 250, 250),
    ("Notebook", "Stationery", 60, 500), ("Pen Pack", "Stationery", 50, 500),
    ("Water Bottle", "Home", 299, 200), ("Lunch Box", "Home", 399, 200),
]

# products that are often bought together
AFFINITY = {"Bread": "Butter", "Tea Powder": "Sugar 1kg", "Chips": "Cold Drink",
            "Phone Charger": "Power Bank", "Shampoo": "Soap", "Notebook": "Pen Pack",
            "Biscuits": "Tea Powder", "Jeans": "T-Shirt"}

# month -> sales level (festival season Oct-Dec is high)
SEASON = {1: 1.0, 2: 0.9, 3: 0.95, 4: 1.0, 5: 1.05, 6: 0.9,
          7: 0.9, 8: 1.0, 9: 1.05, 10: 1.4, 11: 1.5, 12: 1.3}
# category boost in some months
CAT_BOOST = {("Beverages", 4): 1.8, ("Beverages", 5): 2.0, ("Beverages", 6): 1.6,
             ("Clothing", 10): 2.0, ("Clothing", 11): 2.2, ("Electronics", 11): 1.8,
             ("Electronics", 12): 1.6, ("Stationery", 6): 2.0, ("Stationery", 7): 1.8}
HOUR_W = {10: 3, 11: 5, 12: 6, 13: 6, 14: 4, 15: 3, 16: 3, 17: 4, 18: 6, 19: 7, 20: 5, 21: 3}


def chunks(lst, n=5000):
    for i in range(0, len(lst), n):
        yield lst[i:i + n]


conn = get_connection()
cur = conn.cursor()

if "--reset" in sys.argv:
    for t in ["bill_items", "bills", "visits", "customers", "products"]:
        cur.execute(f"DELETE FROM {t}")
        cur.execute(f"ALTER TABLE {t} AUTO_INCREMENT = 1")
    conn.commit()
    print("Old data deleted.")

# ---------- products ----------
cur.execute("SELECT COUNT(*) FROM products")
if cur.fetchone()[0] == 0:
    cur.executemany("INSERT INTO products (name, category, price, stock) VALUES (%s,%s,%s,%s)", PRODUCTS)
    conn.commit()
cur.execute("SELECT product_id, name, category, price FROM products")
prods = cur.fetchall()
pid_by_name = {p[1]: p[0] for p in prods}
print(f"Products: {len(prods)}")

# ---------- customers ----------
today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
start = today - timedelta(days=DAYS)
cur.execute("SELECT COALESCE(MAX(customer_id),0) FROM customers")
prev_max = cur.fetchone()[0]

cust_rows, used = [], set()
for i in range(N_CUSTOMERS):
    while True:
        mobile = "9" + "".join(str(random.randint(0, 9)) for _ in range(9))
        if mobile not in used:
            used.add(mobile)
            break
    created = start if i < 300 else start + timedelta(days=random.randint(0, DAYS - 30))
    emb = json.dumps([round(float(x), 4) for x in np.random.normal(0, 0.1, 128)])
    cust_rows.append((fake.name(), mobile, fake.email(), random.randint(16, 65),
                      fake.city(), emb, created))
cur.executemany("""INSERT INTO customers (name, mobile, email, age, city, face_embedding, created_at)
                   VALUES (%s,%s,%s,%s,%s,%s,%s)""", cust_rows)
conn.commit()
cur.execute("SELECT customer_id, created_at FROM customers WHERE customer_id > %s", (prev_max,))
crows = cur.fetchall()
cust_ids = np.array([r[0] for r in crows])
cust_created = np.array([r[1] for r in crows], dtype="datetime64[s]")
cust_weight = np.random.gamma(0.8, 1.0, len(cust_ids)) + 0.05   # some customers visit more
print(f"Customers added: {len(cust_ids)}")

# ---------- bills, items, visits ----------
cur.execute("SELECT COALESCE(MAX(bill_id),0) FROM bills")
bill_id = cur.fetchone()[0]

names = [p[1] for p in prods]
cats = {p[1]: p[2] for p in prods}
price = {p[1]: float(p[3]) for p in prods}
base_w = np.array([1 / (price[n] ** 0.3) for n in names])
month_w = {}
for m in range(1, 13):
    w = base_w * np.array([CAT_BOOST.get((cats[n], m), 1.0) for n in names])
    month_w[m] = w / w.sum()

hours = list(HOUR_W.keys())
hour_p = np.array(list(HOUR_W.values()), dtype=float)
hour_p /= hour_p.sum()

bills_rows, items_rows, visit_rows = [], [], []
for d in range(DAYS):
    day = start + timedelta(days=d)
    mask = cust_created <= np.datetime64(day)
    if mask.sum() == 0:
        continue
    p = cust_weight[mask] / cust_weight[mask].sum()
    avail = cust_ids[mask]

    growth = 1 + 0.3 * d / DAYS
    lam = 30 * SEASON[day.month] * (1.3 if day.weekday() >= 5 else 1.0) * growth
    for _ in range(np.random.poisson(lam)):
        bill_id += 1
        cid = int(np.random.choice(avail, p=p))
        when = day + timedelta(hours=int(np.random.choice(hours, p=hour_p)),
                               minutes=random.randint(0, 59))

        n_items = int(np.random.choice([1, 2, 3, 4, 5, 6], p=[.2, .25, .25, .15, .1, .05]))
        chosen = [names[int(np.random.choice(len(names), p=month_w[day.month]))]]
        if chosen[0] in AFFINITY and random.random() < 0.5:
            chosen.append(AFFINITY[chosen[0]])
        while len(chosen) < n_items:
            nm = names[int(np.random.choice(len(names), p=month_w[day.month]))]
            if nm not in chosen:
                chosen.append(nm)

        total = 0.0
        for nm in chosen:
            q = int(np.random.choice([1, 2, 3], p=[.7, .2, .1]))
            total += q * price[nm]
            items_rows.append((bill_id, pid_by_name[nm], q, price[nm]))
        bills_rows.append((bill_id, cid, when, round(total, 2)))
        visit_rows.append((cid, when - timedelta(minutes=random.randint(15, 90))))

for ch in chunks(bills_rows):
    cur.executemany("INSERT INTO bills (bill_id, customer_id, bill_date, total_amount) VALUES (%s,%s,%s,%s)", ch)
for ch in chunks(items_rows):
    cur.executemany("INSERT INTO bill_items (bill_id, product_id, quantity, price) VALUES (%s,%s,%s,%s)", ch)
for ch in chunks(visit_rows):
    cur.executemany("INSERT INTO visits (customer_id, entry_time) VALUES (%s,%s)", ch)
conn.commit()
conn.close()
print(f"Bills: {len(bills_rows)} | Items: {len(items_rows)} | Visits: {len(visit_rows)}")
print("Done. Now run: streamlit run app.py")