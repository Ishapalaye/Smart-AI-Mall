from collections import Counter
from itertools import combinations
import pandas as pd


def pair_rules(items, min_support=0.01):
    """items needs columns: bill_id, product.
    support    = how many bills have both products
    confidence = if A is bought, chance that B is also bought
    lift       = more than 1 means they really go together"""
    baskets = items.groupby("bill_id")["product"].apply(lambda s: sorted(set(s)))
    n = len(baskets)
    single, pair = Counter(), Counter()
    for b in baskets:
        single.update(b)
        pair.update(combinations(b, 2))

    rows = []
    for (a, b), c in pair.items():
        support = c / n
        if support < min_support:
            continue
        for x, y in ((a, b), (b, a)):
            conf = c / single[x]
            lift = conf / (single[y] / n)
            rows.append({"if_customer_buys": x, "also_recommend": y,
                         "support": round(support, 4),
                         "confidence": round(conf, 3), "lift": round(lift, 2)})
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values("lift", ascending=False).reset_index(drop=True)