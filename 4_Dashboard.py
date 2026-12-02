# PAGE: Dashboard - black bordered chart cards, large axis fonts, clean professional look
import pandas as pd
import plotly.express as px
import streamlit as st
from db import fetch_df
from ui import apply_theme, hero, kpis

apply_theme("Dashboard", "📊")
hero("Sales Dashboard", "Sales, products, customers and visitors at a glance.", "📊", small=True)

# ======== EASY SETTINGS (change here) ========
BORDER = "3px solid #000000"     # border around every chart card (thickness + colour)
AXIS_FONT = 15                   # numbers on x / y axis
AXIS_TITLE_FONT = 17             # names of x / y axis
CHART_TITLE_FONT = 21            # chart heading
COLORS = ["#0C831F", "#F8CB46", "#2563EB", "#EF4444", "#8B5CF6", "#14B8A6", "#F97316", "#EC4899"]

st.markdown("""
<style>
div[data-testid="stVerticalBlockBorderWrapper"]{border:__BORDER__ !important;border-radius:16px !important;
  box-shadow:4px 4px 0 rgba(0,0,0,.12);padding:6px 10px}
.kpi{border:__BORDER__ !important;border-radius:16px !important;box-shadow:4px 4px 0 rgba(0,0,0,.12)}
.kpi-l{font-weight:600;color:#111 !important}
</style>""".replace("__BORDER__", BORDER), unsafe_allow_html=True)


def card(fig, height=420):
    """Draw one chart inside a black bordered card with big, clear fonts."""
    fig.update_layout(
        height=height, template="plotly_white", colorway=COLORS,
        font=dict(family="Poppins, Arial, sans-serif", size=AXIS_FONT, color="#111111"),
        title=dict(font=dict(size=CHART_TITLE_FONT, color="#000000"), x=0.02),
        margin=dict(l=20, r=20, t=70, b=20),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(font=dict(size=AXIS_FONT)),
        hoverlabel=dict(font_size=15),
    )
    fig.update_xaxes(tickfont=dict(size=AXIS_FONT, color="#111"), title_font=dict(size=AXIS_TITLE_FONT, color="#000"),
                     showline=True, linewidth=2, linecolor="#000", gridcolor="#E5E7EB", automargin=True)
    fig.update_yaxes(tickfont=dict(size=AXIS_FONT, color="#111"), title_font=dict(size=AXIS_TITLE_FONT, color="#000"),
                     showline=True, linewidth=2, linecolor="#000", gridcolor="#E5E7EB", automargin=True)
    fig.update_traces(textfont_size=AXIS_FONT, selector=dict(type="pie"))
    with st.container(border=True):
        st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------- data
bills = fetch_df("SELECT bill_id, customer_id, bill_date, total_amount FROM bills")
if bills.empty:
    st.warning("No bills yet. Make bills in the Billing page or run generate_data.py")
    st.stop()
bills["bill_date"] = pd.to_datetime(bills["bill_date"])

d_min, d_max = bills["bill_date"].min().date(), bills["bill_date"].max().date()
rng = st.sidebar.date_input("Date range", (d_min, d_max), min_value=d_min, max_value=d_max)
if len(rng) != 2:
    st.stop()
start, end = pd.Timestamp(rng[0]), pd.Timestamp(rng[1]) + pd.Timedelta(days=1)
bills = bills[(bills["bill_date"] >= start) & (bills["bill_date"] < end)]
if bills.empty:
    st.info("No bills in this date range.")
    st.stop()

items = fetch_df("""SELECT bi.bill_id, p.name AS product, p.category, bi.quantity, bi.price
                    FROM bill_items bi JOIN products p ON p.product_id = bi.product_id""")
items = items[items["bill_id"].isin(bills["bill_id"])].copy()
items["revenue"] = items["quantity"] * items["price"]

customers = fetch_df("SELECT customer_id, age, city, created_at FROM customers")
visits = fetch_df("SELECT customer_id, entry_time FROM visits")
visits["entry_time"] = pd.to_datetime(visits["entry_time"])
visits = visits[(visits["entry_time"] >= start) & (visits["entry_time"] < end)]

# ---------------------------------------------------------------- KPI cards
kpis([("Total sales (₹)", f"{bills['total_amount'].sum():,.0f}"),
      ("Total bills", f"{len(bills):,}"),
      ("Average bill (₹)", f"{bills['total_amount'].mean():,.0f}"),
      ("Unique customers", f"{bills['customer_id'].nunique():,}")])

# ---------------------------------------------------------------- row 1: monthly sales + category
c1, c2 = st.columns(2, gap="large")
m = (bills.assign(month=bills["bill_date"].dt.to_period("M").dt.to_timestamp())
          .groupby("month")["total_amount"].sum().reset_index())
with c1:
    fig = px.line(m, x="month", y="total_amount", markers=True, title="Monthly Sales",
                  labels={"total_amount": "Sales (₹)", "month": "Month"})
    fig.update_traces(line=dict(width=3), marker=dict(size=8))
    card(fig)
with c2:
    cat = items.groupby("category")["revenue"].sum().reset_index()
    fig = px.pie(cat, names="category", values="revenue", title="Sales by Category", hole=0.45,
                 color_discrete_sequence=COLORS)
    fig.update_traces(textinfo="percent", marker=dict(line=dict(color="#000", width=1.5)))
    card(fig)

# ---------------------------------------------------------------- row 2: top products + peak hours
c3, c4 = st.columns(2, gap="large")
with c3:
    top = items.groupby("product")["revenue"].sum().nlargest(10).reset_index().sort_values("revenue")
    fig = px.bar(top, x="revenue", y="product", orientation="h", title="Top 10 Products",
                 labels={"revenue": "Sales (₹)", "product": "Product"}, text_auto=".2s")
    fig.update_traces(marker_line_color="#000", marker_line_width=1.2, textposition="outside", cliponaxis=False)
    card(fig, height=460)
with c4:
    hours = visits.assign(hour=visits["entry_time"].dt.hour).groupby("hour").size().reset_index(name="visitors")
    fig = px.bar(hours, x="hour", y="visitors", title="Peak Hours (Visitors)",
                 labels={"hour": "Hour of day (24h)", "visitors": "Visitors"}, text_auto=".2s")
    fig.update_traces(marker_line_color="#000", marker_line_width=1.2, textposition="outside", cliponaxis=False)
    fig.update_xaxes(dtick=1)
    card(fig, height=460)

# ---------------------------------------------------------------- row 3: new vs old + age group
c5, c6 = st.columns(2, gap="large")
with c5:
    vc = visits.groupby("customer_id").size()
    kind = pd.DataFrame({"type": ["New (1 visit)", "Old (2+ visits)"],
                         "customers": [int((vc == 1).sum()), int((vc > 1).sum())]})
    fig = px.pie(kind, names="type", values="customers", title="New vs Old Customers", hole=0.45,
                 color_discrete_sequence=COLORS)
    fig.update_traces(textinfo="percent+value", marker=dict(line=dict(color="#000", width=1.5)))
    card(fig)
with c6:
    b = bills.merge(customers, on="customer_id", how="left")
    b["age_group"] = pd.cut(b["age"], [0, 18, 25, 35, 50, 100], labels=["<18", "18-25", "26-35", "36-50", "50+"])
    ag = b.groupby("age_group", observed=True)["total_amount"].sum().reset_index()
    fig = px.bar(ag, x="age_group", y="total_amount", title="Sales by Age Group",
                 labels={"age_group": "Age group", "total_amount": "Sales (₹)"}, text_auto=".2s")
    fig.update_traces(marker_line_color="#000", marker_line_width=1.2, textposition="outside", cliponaxis=False)
    card(fig)

# ---------------------------------------------------------------- row 4: daily visitors (full width)
daily = visits.assign(day=visits["entry_time"].dt.date).groupby("day").size().reset_index(name="visitors")
fig = px.line(daily, x="day", y="visitors", title="Daily Visitors", labels={"day": "Date", "visitors": "Visitors"})
fig.update_traces(line=dict(width=2.5))
card(fig, height=400)