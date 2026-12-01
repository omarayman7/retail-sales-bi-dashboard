"""
data_utils.py - loading, filtering and summarising the data.

This file uses only pandas (no Streamlit, no Plotly), so every calculation
here is easy to read and easy to test on its own.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

import config


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------
def plural(n, word):
    """plural(1, 'transaction') -> '1 transaction'; plural(2, ...) -> '2 transactions'."""
    return f"{int(n):,} {word}" if int(n) == 1 else f"{int(n):,} {word}s"


def fmt_date(d):
    """Format a date like '1 Jan 2024' (works on Windows, Mac and Linux)."""
    d = pd.Timestamp(d)
    return f"{d.day} {d:%b %Y}"


# ----------------------------------------------------------------------------
# Loading and filtering
# ----------------------------------------------------------------------------
@dataclass
class Filters:
    """Everything the user chose in the sidebar."""
    date_start: pd.Timestamp
    date_end: pd.Timestamp
    categories: list
    genders: list
    age_groups: list
    age_min: int
    age_max: int


def load_data(path=config.DATA_PATH):
    """Read the cleaned CSV (read-only: we never write to it)."""
    df = pd.read_csv(path, parse_dates=["date"])
    missing = [c for c in config.REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError("The data file is missing these columns: " + ", ".join(missing))
    # Make age groups sort in a natural order (18-25 first, 56-64 last)
    df["age_group"] = pd.Categorical(df["age_group"], categories=config.AGE_GROUP_ORDER, ordered=True)
    return df


def apply_filters(df, f):
    """Keep only the rows that match ALL the sidebar choices."""
    mask = (
        (df["date"] >= f.date_start)
        & (df["date"] <= f.date_end)
        & df["product_category"].isin(f.categories)
        & df["gender"].isin(f.genders)
        & df["age_group"].isin(f.age_groups)
        & df["age"].between(f.age_min, f.age_max)
    )
    return df.loc[mask].copy()


# ----------------------------------------------------------------------------
# Monthly summary (with the "incomplete month" rule)
# ----------------------------------------------------------------------------
def _growth(m, col):
    """Month-over-month % change, only between two COMPLETE, consecutive months."""
    out = [np.nan] * len(m)
    for i in range(1, len(m)):
        prev, cur = m.loc[i - 1, col], m.loc[i, col]
        both_complete = bool(m.loc[i, "is_complete"]) and bool(m.loc[i - 1, "is_complete"])
        if both_complete and pd.notna(prev) and pd.notna(cur) and prev > 0:
            out[i] = cur / prev - 1
    return out


def monthly_summary(df, window_start, window_end):
    """
    One row per calendar month between window_start and window_end.

    A month is COMPLETE only if the data window covers every day of that month.
    The window is the dataset's own date range, narrowed by the user's date filter.
    So Jan 2024 (the dataset ends on 1 Jan 2024) is automatically incomplete,
    and so is a month the user cuts in half with the date filter.
    Incomplete months get no growth percentage.
    """
    window_start = pd.Timestamp(window_start).normalize()
    window_end = pd.Timestamp(window_end).normalize()
    periods = pd.period_range(window_start, window_end, freq="M")

    grouped = df.groupby(df["date"].dt.to_period("M")).agg(
        revenue=("total_amount", "sum"),
        transactions=("transaction_id", "count"),
        units=("quantity", "sum"),
    )
    m = grouped.reindex(periods, fill_value=0)  # months with no sales show 0
    m.index.name = "period"
    m = m.reset_index()

    m["month_start"] = m["period"].dt.start_time
    m["month_end"] = m["period"].dt.end_time.dt.normalize()
    m["label"] = m["month_start"].dt.strftime("%b %Y")
    m["is_complete"] = (m["month_start"] >= window_start) & (m["month_end"] <= window_end)
    m["aov"] = m["revenue"] / m["transactions"].where(m["transactions"] > 0)
    m["revenue_growth"] = _growth(m, "revenue")
    m["aov_growth"] = _growth(m, "aov")
    return m


def latest_growth(monthly, col):
    """The most recent available month-over-month change, or None."""
    valid = monthly[monthly[col].notna()]
    if valid.empty:
        return None
    i = valid.index[-1]
    return {"label": monthly.loc[i, "label"], "prev_label": monthly.loc[i - 1, "label"], "pct": monthly.loc[i, col]}


def best_month(monthly):
    """Strongest month by revenue. Prefers complete months."""
    pool = monthly[monthly["is_complete"] & (monthly["revenue"] > 0)]
    if pool.empty:
        pool = monthly[monthly["revenue"] > 0]
    if pool.empty:
        return None
    return pool.loc[pool["revenue"].idxmax()]


# ----------------------------------------------------------------------------
# Summaries used by the KPI cards and charts
# ----------------------------------------------------------------------------
def kpi_summary(df):
    revenue = int(df["total_amount"].sum())
    transactions = len(df)
    units = int(df["quantity"].sum())
    return {
        "revenue": revenue,
        "transactions": transactions,
        "units": units,
        "aov": revenue / transactions if transactions else 0.0,
        "units_per_transaction": units / transactions if transactions else 0.0,
    }


def category_summary(df):
    c = df.groupby("product_category").agg(
        revenue=("total_amount", "sum"),
        transactions=("transaction_id", "count"),
        units=("quantity", "sum"),
    ).reset_index()
    c["aov"] = c["revenue"] / c["transactions"]
    c["share"] = c["revenue"] / c["revenue"].sum()
    return c.sort_values("revenue", ascending=False).reset_index(drop=True)


def age_group_summary(df):
    a = df.groupby("age_group", observed=True).agg(
        revenue=("total_amount", "sum"),
        transactions=("transaction_id", "count"),
    ).reset_index()
    a["aov"] = a["revenue"] / a["transactions"]
    a["share"] = a["revenue"] / a["revenue"].sum()
    return a


def age_gender_summary(df):
    a = df.groupby(["age_group", "gender"], observed=True).agg(
        revenue=("total_amount", "sum"),
        transactions=("transaction_id", "count"),
    ).reset_index()
    a["aov"] = a["revenue"] / a["transactions"]
    return a


def gender_summary(df):
    g = df.groupby("gender").agg(
        revenue=("total_amount", "sum"),
        transactions=("transaction_id", "count"),
    ).reset_index()
    g["aov"] = g["revenue"] / g["transactions"]
    g["share"] = g["revenue"] / g["revenue"].sum()
    return g


def month_category_matrix(df, monthly):
    """
    Revenue table: rows = product category, columns = 0..n-1 (same order as `monthly`).
    A cell is NaN when that category had no sales that month.
    """
    periods = pd.PeriodIndex(monthly["period"], freq="M")
    g = df.groupby([df["date"].dt.to_period("M"), "product_category"])["total_amount"].sum()
    matrix = g.unstack(0).reindex(columns=periods)
    matrix.columns = range(len(monthly))
    order = matrix.sum(axis=1).sort_values(ascending=False).index
    return matrix.loc[order]
