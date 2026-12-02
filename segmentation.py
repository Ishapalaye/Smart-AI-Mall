import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


def rfm_segments(bills, k=3):
    """R = days since last purchase, F = number of bills, M = total money spent"""
    now = bills["bill_date"].max() + pd.Timedelta(days=1)
    rfm = bills.groupby("customer_id").agg(
        recency=("bill_date", lambda x: (now - x.max()).days),
        frequency=("bill_id", "count"),
        monetary=("total_amount", "sum"),
    ).reset_index()

    if len(rfm) < k:
        rfm["segment"] = "All customers"
        return rfm

    X = StandardScaler().fit_transform(rfm[["recency", "frequency", "monetary"]])
    rfm["cluster"] = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(X)

    # name clusters: highest average spending = High spenders
    order = rfm.groupby("cluster")["monetary"].mean().sort_values(ascending=False).index.tolist()
    names = ["High spenders", "Regular customers", "Low / rare customers"]
    rfm["segment"] = rfm["cluster"].map({c: names[i] for i, c in enumerate(order)})
    return rfm.drop(columns="cluster")