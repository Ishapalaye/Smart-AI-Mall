# PAGE: Prediction - ML results in black bordered cards, big fonts, professional look
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from db import fetch_df
from ui import apply_theme, hero, kpis, section
from ml.forecast import monthly_sales, forecast_sales, high_demand_months, product_demand
from ml.segmentation import rfm_segments
from ml.recommendation import pair_rules

apply_theme("Prediction", "🔮")
hero("ML Predictions", "Sales forecast, product demand, customer groups and recommendations.", "🔮", small=True)

# ======== EASY SETTINGS (change here) ========
BORDER = "3px solid #000000"     # border around every card (thickness + colour)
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
button[data-baseweb="tab"] p{font-size:17px !important;font-weight:600}
</style>""".replace("__BORDER__", BORDER), unsafe_allow_html=True)


def card(fig, height=430):
    """Draw one chart inside a black bordered card with big, clear fonts."""
    fig.update_layout(
        height=height, template="plotly_white", colorway=COLORS,
        font=dict(family="Poppins, Arial, sans-serif", size=AXIS_FONT, color="#111111"),
        title=dict(font=dict(size=CHART_TITLE_FONT, color="#000000"), x=0.02),
        margin=dict(l=20, r=20, t=70, b=20),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(font=dict(size=AXIS_FONT)), hoverlabel=dict(font_size=15))
    fig.update_xaxes(tickfont=dict(size=AXIS_FONT, color="#111"), title_font=dict(size=AXIS_TITLE_FONT, color="#000"),
                     showline=True, linewidth=2, linecolor="#000", gridcolor="#E5E7EB", automargin=True)
    fig.update_yaxes(tickfont=dict(size=AXIS_FONT, color="#111"), title_font=dict(size=AXIS_TITLE_FONT, color="#000"),
                     showline=True, linewidth=2, linecolor="#000", gridcolor="#E5E7EB", automargin=True)
    fig.update_traces(textfont_size=AXIS_FONT, selector=dict(type="pie"))
    with st.container(border=True):
        st.plotly_chart(fig, use_container_width=True)


def table(df, **kwargs):
    """Show a table inside a bordered card."""
    with st.container(border=True):
        st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)


# ---------------------------------------------------------------- data + ML (run once)
bills = fetch_df("SELECT bill_id, customer_id, bill_date, total_amount FROM bills")
if bills.empty:
    st.warning("No data. Run generate_data.py or make some bills.")
    st.stop()
bills["bill_date"] = pd.to_datetime(bills["bill_date"])

items = fetch_df("""SELECT bi.bill_id, p.name AS product, bi.quantity, b.bill_date
                    FROM bill_items bi
                    JOIN products p ON p.product_id = bi.product_id
                    JOIN bills b ON b.bill_id = bi.bill_id""")
items["bill_date"] = pd.to_datetime(items["bill_date"])

periods = st.sidebar.slider("Months to predict", 1, 6, 3)

monthly = monthly_sales(bills)
fc = forecast_sales(monthly, periods)
hd, top3 = None, []
if fc is not None:
    hd = high_demand_months(monthly)
    top3 = hd.nlargest(3, "sales")["month_name"].tolist()

dem = product_demand(items)
if dem is not None:
    stock = fetch_df("SELECT name AS product, stock FROM products")
    dem = dem.merge(stock, on="product", how="left")
    dem["stock"] = dem["stock"].fillna(0).astype(int)
    dem["suggested_reorder"] = (dem["predicted_next_month_qty"] - dem["stock"]).clip(lower=0)

seg = rfm_segments(bills)
cust = fetch_df("SELECT customer_id, name, mobile FROM customers")
seg = seg.merge(cust, on="customer_id", how="left")

# ---------------------------------------------------------------- KPI cards
kpis([
    ("Next month forecast", f"₹{fc['predicted_sales'].iloc[0]:,.0f}" if fc is not None else "-"),
    ("Peak sales month", top3[0] if top3 else "-"),
    ("Products to restock", f"{int((dem['suggested_reorder'] > 0).sum())}" if dem is not None else "-"),
    ("High-spending customers", f"{int((seg['segment'] == 'High spenders').sum()):,}"),
])

tab1, tab2, tab3, tab4 = st.tabs(
    ["📈 Sales Forecast", "📦 Product Demand", "👥 Customer Groups", "🛒 Recommendation"])

# ================================================================ TAB 1: SALES FORECAST
with tab1:
    if fc is None:
        st.info("Need at least 6 complete months of data.")
    else:
        section("Sales forecast")
        st.caption("Green line = real monthly sales. Orange dashed line = predicted sales. "
                   "Change the number of months in the left sidebar.")
        last = monthly.iloc[-1]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=monthly["month_start"], y=monthly["sales"], mode="lines+markers", name="Actual",
                                 line=dict(width=3, color="#0C831F"), marker=dict(size=8)))
        fig.add_trace(go.Scatter(x=[last["month_start"], *fc["month_start"]],
                                 y=[last["sales"], *fc["predicted_sales"]], mode="lines+markers", name="Predicted",
                                 line=dict(width=3, dash="dash", color="#F59E0B"),
                                 marker=dict(size=10, symbol="diamond")))
        fig.update_layout(title="Monthly Sales: Actual vs Predicted", xaxis_title="Month", yaxis_title="Sales (₹)")
        card(fig, height=460)

        c1, c2 = st.columns([1, 1.6], gap="large")
        with c1:
            section("Predicted sales")
            out = pd.DataFrame({"Month": fc["month_start"].dt.strftime("%b %Y"),
                                "Predicted sales": fc["predicted_sales"].round(0)})
            table(out, column_config={"Predicted sales": st.column_config.NumberColumn(format="₹%.0f")})
            st.success(f"🔥 High-demand months: {', '.join(top3)}")
        with c2:
            hd["highlight"] = hd["month_name"].apply(lambda x: "High demand" if x in top3 else "Other months")
            fig = px.bar(hd, x="month_name", y="sales", color="highlight", text_auto=".2s",
                         title="Average Sales by Month (Seasonality)",
                         labels={"month_name": "Month", "sales": "Average sales (₹)", "highlight": ""},
                         color_discrete_map={"High demand": "#0C831F", "Other months": "#9CA3AF"})
            fig.update_traces(marker_line_color="#000", marker_line_width=1.2, textposition="outside", cliponaxis=False)
            card(fig)

# ================================================================ TAB 2: PRODUCT DEMAND
with tab2:
    if dem is None:
        st.info("Need at least 3 complete months of data.")
    else:
        need = dem[dem["suggested_reorder"] > 0]
        if len(need):
            st.warning(f"⚠️ {len(need)} product(s) need restocking for next month.")
        else:
            st.success("All products have enough stock for next month. 👍")

        section("Demand and inventory plan")
        table(dem, column_config={
            "product": "Product", "last_month_qty": "Last month qty",
            "predicted_next_month_qty": "Predicted next month", "stock": "Current stock",
            "suggested_reorder": "Suggested reorder"})

        c1, c2 = st.columns(2, gap="large")
        with c1:
            fig = px.bar(dem.head(15), x="product", y="predicted_next_month_qty", text_auto=True,
                         title="Top 15 Products: Predicted Demand",
                         labels={"product": "Product", "predicted_next_month_qty": "Units next month"})
            fig.update_traces(marker_color="#0C831F", marker_line_color="#000", marker_line_width=1.2,
                              textposition="outside", cliponaxis=False)
            fig.update_xaxes(tickangle=-40)
            card(fig, height=480)
        with c2:
            d10 = dem.head(10).melt(id_vars="product", value_vars=["stock", "predicted_next_month_qty"],
                                    var_name="type", value_name="units")
            d10["type"] = d10["type"].map({"stock": "Current stock", "predicted_next_month_qty": "Predicted demand"})
            fig = px.bar(d10, x="product", y="units", color="type", barmode="group", text_auto=".2s",
                         title="Stock vs Predicted Demand (Top 10)",
                         labels={"product": "Product", "units": "Units", "type": ""},
                         color_discrete_map={"Current stock": "#0C831F", "Predicted demand": "#F59E0B"})
            fig.update_traces(marker_line_color="#000", marker_line_width=1.0)
            fig.update_xaxes(tickangle=-40)
            card(fig, height=480)

# ================================================================ TAB 3: CUSTOMER GROUPS
with tab3:
    section("Customer groups (RFM + K-Means)")
    st.caption("R = days since last purchase, F = number of bills, M = total money spent.")
    cnt = seg["segment"].value_counts().reset_index()
    cnt.columns = ["segment", "customers"]
    c1, c2 = st.columns(2, gap="large")
    with c1:
        fig = px.pie(cnt, names="segment", values="customers", title="Customer Groups", hole=0.45,
                     color_discrete_sequence=COLORS)
        fig.update_traces(textinfo="percent+value", marker=dict(line=dict(color="#000", width=1.5)))
        card(fig)
    with c2:
        fig = px.scatter(seg, x="frequency", y="monetary", color="segment", opacity=0.85,
                         title="Frequency vs Spending",
                         labels={"frequency": "Number of bills", "monetary": "Total spent (₹)", "segment": ""},
                         color_discrete_sequence=COLORS)
        fig.update_traces(marker=dict(size=9, line=dict(width=0.8, color="#000")))
        card(fig)

    section("Group summary")
    summary = (seg.groupby("segment")
                  .agg(customers=("customer_id", "count"), avg_bills=("frequency", "mean"),
                       avg_spend=("monetary", "mean")).round(0).reset_index())
    table(summary, column_config={"segment": "Group", "customers": "Customers",
                                  "avg_bills": "Average bills",
                                  "avg_spend": st.column_config.NumberColumn("Average spend", format="₹%.0f")})

    pick = st.selectbox("Show customers of group", sorted(seg["segment"].unique()))
    show = seg[seg["segment"] == pick].sort_values("monetary", ascending=False)
    table(show[["customer_id", "name", "mobile", "recency", "frequency", "monetary", "segment"]],
          column_config={"customer_id": "ID", "name": "Name", "mobile": "Mobile",
                         "recency": "Days since last bill", "frequency": "Bills",
                         "monetary": st.column_config.NumberColumn("Total spent", format="₹%.0f"),
                         "segment": "Group"})
    st.info("💡 Tip: give discounts to 'Low / rare customers' and rewards to 'High spenders'.")

# ================================================================ TAB 4: RECOMMENDATION
with tab4:
    section("Products bought together")
    st.caption("Lift above 1 means the two products are really bought together (not by chance).")
    sup = st.slider("Minimum support (lower = more rules)", 0.005, 0.1, 0.01, 0.005)
    rules = pair_rules(items, sup)
    if rules.empty:
        st.info("No rules found. Reduce the minimum support.")
    else:
        top = rules.head(10).copy()
        top["pair"] = top["if_customer_buys"] + "  →  " + top["also_recommend"]
        fig = px.bar(top.sort_values("lift"), x="lift", y="pair", orientation="h", text_auto=".2f",
                     title="Top 10 Product Pairs (by lift)", labels={"lift": "Lift", "pair": "Product pair"})
        fig.update_traces(marker_color="#0C831F", marker_line_color="#000", marker_line_width=1.2,
                          textposition="outside", cliponaxis=False)
        card(fig, height=470)

        c1, c2 = st.columns([1.6, 1], gap="large")
        with c1:
            table(rules.head(50), column_config={
                "if_customer_buys": "If customer buys", "also_recommend": "Also recommend",
                "support": "Support", "confidence": "Confidence", "lift": "Lift"})
        with c2:
            with st.container(border=True):
                st.markdown("#### 🛒 Live recommendation")
                prod = st.selectbox("Customer is buying", sorted(items["product"].unique()))
                rec = rules[rules["if_customer_buys"] == prod].head(5)
                if len(rec):
                    st.success("Recommend: " + ", ".join(rec["also_recommend"]))
                else:
                    st.info("No recommendation for this product.")