import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


def monthly_sales(bills):
    """Total sales per month (current incomplete month is removed)."""
    df = bills.copy()
    df["month_start"] = df["bill_date"].dt.to_period("M").dt.to_timestamp()
    out = df.groupby("month_start")["total_amount"].sum().reset_index(name="sales")
    this_month = pd.Timestamp.today().to_period("M").to_timestamp()
    return out[out["month_start"] < this_month].reset_index(drop=True)


def _features(t, months):
    """trend (t) + month of year (Jan..Dec) as 0/1 columns"""
    X = pd.DataFrame({"t": np.asarray(t)})
    months = np.asarray(months)
    for m in range(1, 13):
        X[f"m{m}"] = (months == m).astype(int)
    return X


def forecast_sales(monthly, periods=3):
    """Linear Regression with trend + seasonality. Needs 6+ months data."""
    m = monthly.sort_values("month_start").reset_index(drop=True)
    if len(m) < 6:
        return None
    t = np.arange(len(m))
    model = LinearRegression().fit(_features(t, m["month_start"].dt.month), m["sales"])

    future = [m["month_start"].iloc[-1] + pd.DateOffset(months=i) for i in range(1, periods + 1)]
    ft = np.arange(len(m), len(m) + periods)
    pred = model.predict(_features(ft, [d.month for d in future]))
    return pd.DataFrame({"month_start": future, "predicted_sales": np.maximum(pred, 0)})


def high_demand_months(monthly):
    """Average sales for each calendar month (Jan..Dec)."""
    df = monthly.copy()
    df["month"] = df["month_start"].dt.month
    out = df.groupby("month")["sales"].mean().reset_index()
    out["month_name"] = out["month"].apply(lambda x: pd.Timestamp(2000, x, 1).strftime("%b"))
    return out.sort_values("month")


def product_demand(items):
    """Predict next month quantity for every product.
    items needs columns: product, quantity, bill_date"""
    df = items.copy()
    df["month_start"] = df["bill_date"].dt.to_period("M").dt.to_timestamp()
    this_month = pd.Timestamp.today().to_period("M").to_timestamp()
    df = df[df["month_start"] < this_month]
    pivot = df.pivot_table(index="month_start", columns="product",
                           values="quantity", aggfunc="sum", fill_value=0).sort_index()
    if len(pivot) < 3:
        return None

    t = np.arange(len(pivot)).reshape(-1, 1)
    rows = []
    for prod in pivot.columns:
        y = pivot[prod].values
        pred = LinearRegression().fit(t, y).predict([[len(pivot)]])[0]
        rows.append({"product": prod,
                     "last_month_qty": int(y[-1]),
                     "predicted_next_month_qty": int(max(round(pred), 0))})
    return pd.DataFrame(rows).sort_values("predicted_next_month_qty", ascending=False)