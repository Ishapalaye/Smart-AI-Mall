import mysql.connector
import pandas as pd
from decimal import Decimal

DB_CONFIG = dict(
    host="localhost",
    user="root",
    password="mysql",  
    database="smart_mall",
)


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def fetch_df(sql, params=None):
    """Run a SELECT query and return a pandas DataFrame."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params or ())
    rows = cur.fetchall()
    conn.close()
    df = pd.DataFrame(rows)
    # MySQL DECIMAL -> float (so charts and ML work)
    for col in df.columns:
        s = df[col].dropna()
        if len(s) and isinstance(s.iloc[0], Decimal):
            df[col] = df[col].astype(float)
    return df


def execute(sql, params=None):
    """Run INSERT / UPDATE / DELETE. Returns last inserted id."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params or ())
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id