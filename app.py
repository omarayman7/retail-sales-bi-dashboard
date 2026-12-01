"""
app.py - the Streamlit dashboard. Run it with:   streamlit run app.py

Reading order (top to bottom):
  1. page setup and data loading
  2. sidebar filters
  3. KPI cards
  4. four charts
  5. automated insights
  6. drill-down table and CSV download
"""
import pandas as pd
import streamlit as st

import charts
import config
import data_utils as du
import insights
import ui

st.set_page_config(page_title="Retail Performance Dashboard", layout="wide", initial_sidebar_state="expanded")
ui.inject_css()


def show(fig, key):
    """Display a Plotly chart full-width. Works on both older and newer Streamlit versions."""
    cfg = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, use_container_width=True, config=cfg, key=key)
    except Exception:
        st.plotly_chart(fig, width="stretch", config=cfg, key=key)


# ----------------------------------------------------------------------------
# 1. Load the cleaned dataset (cached, so it is read from disk only once)
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def get_data():
    return du.load_data()


try:
    df_all = get_data()
except FileNotFoundError:
    st.error(f"Could not find the data file at: {config.DATA_PATH}\n\n"
             "Make sure retail_sales_cleaned.csv is inside the 'data' folder, next to app.py.")
    st.stop()
except ValueError as err:
    st.error(str(err))
    st.stop()

ui.header(df_all)

# ----------------------------------------------------------------------------
# 2. Sidebar filters
# ----------------------------------------------------------------------------
data_min, data_max = df_all["date"].min().date(), df_all["date"].max().date()
all_cats = sorted(df_all["product_category"].unique())
all_genders = sorted(df_all["gender"].unique())
age_lo, age_hi = int(df_all["age"].min()), int(df_all["age"].max())

# The starting value of every filter (also used by the Reset button)
DEFAULTS = {
    "f_date": (data_min, data_max),
    "f_cat": all_cats,
    "f_gender": all_genders,
    "f_age_grp": list(config.AGE_GROUP_ORDER),
    "f_age": (age_lo, age_hi),
}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)


def reset_filters():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


st.sidebar.header("Filters")
st.sidebar.caption("The KPIs, charts and insights all follow these filters.")
date_value = st.sidebar.date_input("Date range", min_value=data_min, max_value=data_max, key="f_date")
sel_cats = st.sidebar.multiselect("Product category", all_cats, key="f_cat")
sel_genders = st.sidebar.multiselect("Gender", all_genders, key="f_gender")
sel_groups = st.sidebar.multiselect("Age group", config.AGE_GROUP_ORDER, key="f_age_grp")
sel_age = st.sidebar.slider("Exact age range", min_value=age_lo, max_value=age_hi, step=1, key="f_age")
st.sidebar.button("Reset all filters", on_click=reset_filters)

# The date picker returns one date while the user is still choosing the second one
if not (isinstance(date_value, (tuple, list)) and len(date_value) == 2):
    st.info("Please pick both a start date and an end date in the sidebar.")
    st.stop()

filters = du.Filters(
    date_start=pd.Timestamp(date_value[0]), date_end=pd.Timestamp(date_value[1]),
    categories=sel_cats, genders=sel_genders, age_groups=sel_groups,
    age_min=sel_age[0], age_max=sel_age[1],
)
filtered = du.apply_filters(df_all, filters)

# Empty result: explain what happened instead of showing broken charts
if filtered.empty:
    st.warning("No transactions match the current filters. Try widening the date range, "
               "and make sure at least one category, gender and age group is selected. "
               "You can also press 'Reset all filters' in the sidebar.")
    st.stop()

st.caption(f"Showing {len(filtered):,} of {len(df_all):,} transactions "
           f"from {du.fmt_date(filters.date_start)} to {du.fmt_date(filters.date_end)}. "
           "Amounts are in the dataset's own currency units.")

# Month table. The window = the dataset's dates, narrowed by the date filter.
window_start = max(df_all["date"].min(), filters.date_start)
window_end = min(df_all["date"].max(), filters.date_end)
monthly = du.monthly_summary(filtered, window_start, window_end)

# ----------------------------------------------------------------------------
# 3. KPI cards
# ----------------------------------------------------------------------------
k = du.kpi_summary(filtered)
rev_sub, rev_kind = ui.growth_text(du.latest_growth(monthly, "revenue_growth"))
aov_sub, aov_kind = ui.growth_text(du.latest_growth(monthly, "aov_growth"))
best = du.best_month(monthly)
if best is None:
    best_value, best_sub = "n/a", "No sales in this selection"
else:
    best_value = best["label"]
    best_sub = f"Revenue {best['revenue']:,.0f}" + ("" if best["is_complete"] else " (incomplete month)")

ui.kpi_strip([
    ("Total revenue", f"{k['revenue']:,.0f}", rev_sub, rev_kind),
    ("Transactions", f"{k['transactions']:,}", f"{k['transactions'] / len(df_all):.1%} of all transactions", ""),
    ("Average order value", f"{k['aov']:,.0f}", aov_sub, aov_kind),
    ("Units sold", f"{k['units']:,}", f"{k['units_per_transaction']:.2f} units per transaction", ""),
    ("Best month", best_value, best_sub, ""),
])

# ----------------------------------------------------------------------------
# 4. Charts
# ----------------------------------------------------------------------------
matrix = du.month_category_matrix(filtered, monthly)

left, right = st.columns([2, 1])
with left:
    with st.container(border=True):
        ui.panel_title("Monthly revenue trend",
                       "Spot seasonality and plan stock and promotions. Dashed lines and hollow markers "
                       "are incomplete months: they are not counted in growth figures.")
        view = st.radio("Trend view", ["Total revenue", "By category"], horizontal=True,
                        label_visibility="collapsed", key="trend_view")
        show(charts.trend_chart(monthly, matrix if view == "By category" else None), "trend")
with right:
    with st.container(border=True):
        ui.panel_title("Revenue by product category", "Where the money comes from, with each category's share.")
        show(charts.category_chart(du.category_summary(filtered)), "category")

left, right = st.columns([1, 1.25])
with left:
    with st.container(border=True):
        ui.panel_title("Revenue by age group and gender", "Which customer segments to target. Hover for average order value.")
        show(charts.age_gender_chart(du.age_gender_summary(filtered)), "age_gender")
with right:
    with st.container(border=True):
        ui.panel_title("Month and category heatmap", "Darker cells earn more. Blank cells had no sales. Use the drill-down below to see the transactions.")
        show(charts.heatmap_chart(matrix, monthly), "heatmap")

# ----------------------------------------------------------------------------
# 5. Automated insights
# ----------------------------------------------------------------------------
ui.section_title("Automated business insights", "Written automatically from the filtered data, so they change when you change the filters.")
ui.insight_grid(insights.generate_insights(filtered, monthly, df_all["date"].max()))

# ----------------------------------------------------------------------------
# 6. Drill-down and download
# ----------------------------------------------------------------------------
ui.section_title("Drill down and export")
with st.container(border=True):
    ui.panel_title("Transactions behind the numbers", "Pick a month and a category to see the individual sales.")
    c1, c2 = st.columns(2)
    month_options = ["All months"] + monthly.loc[monthly["transactions"] > 0, "label"].tolist()
    pick_month = c1.selectbox("Month", month_options)
    pick_cat = c2.selectbox("Category", ["All categories"] + sorted(filtered["product_category"].unique()))

    drill = filtered
    if pick_month != "All months":
        drill = drill[drill["date"].dt.strftime("%b %Y") == pick_month]
    if pick_cat != "All categories":
        drill = drill[drill["product_category"] == pick_cat]

    if drill.empty:
        st.info("No transactions for this month and category.")
    else:
        d = du.kpi_summary(drill)
        m1, m2, m3 = st.columns(3)
        m1.metric("Revenue", f"{d['revenue']:,.0f}")
        m2.metric("Transactions", f"{d['transactions']:,}")
        m3.metric("Average order value", f"{d['aov']:,.0f}")
        show_cols = ["transaction_id", "date", "customer_id", "gender", "age", "product_category",
                     "quantity", "price_per_unit", "total_amount"]
        table = drill[show_cols].sort_values("date").copy()
        table["date"] = table["date"].dt.date
        st.dataframe(table, hide_index=True)

with st.container(border=True):
    ui.panel_title("Download the data", f"Exports the {len(filtered):,} transactions that match the current filters (all 14 columns).")
    export = filtered.copy()
    export["date"] = export["date"].dt.strftime("%Y-%m-%d")
    st.download_button("Download filtered data (CSV)", data=export.to_csv(index=False).encode("utf-8"),
                       file_name="retail_sales_filtered.csv", mime="text/csv")

st.caption("Source: retail_sales_cleaned.csv (cleaned from retail_sales_dataset.csv, 1,000 transactions). "
           "A month counts as incomplete when the data, or your date filter, does not cover every day of it.")
