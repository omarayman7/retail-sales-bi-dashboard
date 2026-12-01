"""
insights.py - automated business insights.

Each insight is a simple rule: look at the CURRENT filtered data, calculate
a few numbers, and fill them into a sentence. Because it runs every time the
filters change, the sentences always match what the charts show.
No AI service is involved, so it is fast, free and easy to explain.
"""
import pandas as pd

import config
import data_utils as du


def _insight(kind, title, text):
    # kind controls the colour of the card: highlight / watch / note
    return {"kind": kind, "title": title, "text": text}


def generate_insights(df, monthly, dataset_end):
    items = []
    if df.empty:
        return items

    # 1. Peak and low month (complete months only, so a half month can't "win")
    full = monthly[monthly["is_complete"] & (monthly["revenue"] > 0)]
    if len(full) >= 2:
        peak = full.loc[full["revenue"].idxmax()]
        low = full.loc[full["revenue"].idxmin()]
        gap = 1 - low["revenue"] / peak["revenue"]
        items.append(_insight(
            "highlight", "Peak and low month",
            f"{peak['label']} was the strongest full month ({peak['revenue']:,.0f} revenue). "
            f"{low['label']} was the weakest ({low['revenue']:,.0f}), which is {gap:.1%} below the peak."))

    # 2. Category leader
    cats = du.category_summary(df)
    if len(cats) >= 2:
        lead, last = cats.iloc[0], cats.iloc[-1]
        behind = 1 - last["revenue"] / lead["revenue"]
        items.append(_insight(
            "highlight", "Category leader",
            f"{lead['product_category']} leads with {lead['share']:.1%} of revenue. "
            f"{last['product_category']} is last, {behind:.1%} below the leader."))

    # 3. Premium products (price per unit at or above the threshold)
    premium = df["price_per_unit"] >= config.PREMIUM_PRICE_THRESHOLD
    if 0 < premium.sum() < len(df):
        rev_share = df.loc[premium, "total_amount"].sum() / df["total_amount"].sum()
        tx_share = premium.mean()
        items.append(_insight(
            "highlight", "Premium items drive revenue",
            f"Items priced at {config.PREMIUM_PRICE_THRESHOLD} or more make up {rev_share:.1%} of revenue "
            f"but only {tx_share:.1%} of transactions."))

    # 4. Age groups (only compare groups with enough transactions)
    ages = du.age_group_summary(df)
    ages = ages[ages["transactions"] >= config.MIN_GROUP_SIZE]
    if len(ages) >= 2:
        top_aov = ages.loc[ages["aov"].idxmax()]
        low_aov = ages.loc[ages["aov"].idxmin()]
        top_rev = ages.loc[ages["revenue"].idxmax()]
        text = (f"Customers aged {top_aov['age_group']} have the highest average order value "
                f"({top_aov['aov']:,.0f}), {top_aov['aov'] / low_aov['aov'] - 1:.1%} above the lowest group, "
                f"{low_aov['age_group']} ({low_aov['aov']:,.0f}).")
        if top_rev["age_group"] != top_aov["age_group"]:
            text += f" The {top_rev['age_group']} group brings in the most revenue ({top_rev['share']:.1%})."
        items.append(_insight("highlight", "Who spends the most", text))

    # 5. Gender
    gen = du.gender_summary(df)
    gen = gen[gen["transactions"] >= config.MIN_GROUP_SIZE]
    if len(gen) == 2:
        hi, lo = gen.loc[gen["aov"].idxmax()], gen.loc[gen["aov"].idxmin()]
        diff = hi["aov"] / lo["aov"] - 1
        if diff < 0.05:
            text = (f"Average order value is almost identical for {hi['gender']} ({hi['aov']:,.0f}) and "
                    f"{lo['gender']} ({lo['aov']:,.0f}), so gender does not change how much a customer spends per order.")
        else:
            text = (f"{hi['gender']} customers spend {diff:.1%} more per order ({hi['aov']:,.0f} vs {lo['aov']:,.0f}).")
        items.append(_insight("highlight", "Gender comparison", text))

    # 6. Growth watch (complete, consecutive months only)
    g = du.latest_growth(monthly, "revenue_growth")
    if g is not None:
        word = "grew" if g["pct"] >= 0 else "fell"
        items.append(_insight(
            "watch", "Latest growth",
            f"Revenue {word} {abs(g['pct']):.1%} in {g['label']} compared with {g['prev_label']} (full months only)."))
    else:
        items.append(_insight(
            "watch", "Latest growth",
            "Month-over-month growth needs two consecutive full months. Widen the date range to see it."))

    # 7. Data notes about incomplete months
    for _, row in monthly[~monthly["is_complete"]].iterrows():
        sub = df[df["date"].dt.to_period("M") == row["period"]]
        if sub.empty:
            continue
        first, last = sub["date"].min(), sub["date"].max()
        days = du.fmt_date(first) if first == last else f"{du.fmt_date(first)} to {du.fmt_date(last)}"
        reason = ("the dataset ends on " + du.fmt_date(dataset_end)
                  if row["month_end"] > pd.Timestamp(dataset_end).normalize()
                  else "the selected date range covers only part of it")
        items.append(_insight(
            "note", f"{row['label']} is an incomplete month",
            f"It contains only {du.plural(len(sub), 'transaction')} (sales on {days}) because {reason}. "
            "It is drawn dashed in the trend chart and left out of month-over-month growth."))
    return items
