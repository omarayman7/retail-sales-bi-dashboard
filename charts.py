"""
charts.py - the four Plotly charts.

Every function receives a ready-made summary table (from data_utils.py)
and returns a Plotly figure. No filtering or maths happens here.
"""
import numpy as np
import plotly.graph_objects as go

import config
from data_utils import plural


def _style(fig, height):
    """Shared look for every chart: transparent background, light grid, clean fonts."""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=config.FONT, color=config.NAVY, size=12),
        hoverlabel=dict(bgcolor="white", font_size=12, font_family=config.FONT),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=False, linecolor=config.GRID, tickfont=dict(color=config.MUTED))
    fig.update_yaxes(gridcolor=config.GRID, zeroline=False, tickfont=dict(color=config.MUTED),
                     tickformat=",.0f")
    return fig


def _add_segments(fig, x, y, complete, color):
    """Draw the line between each pair of months: solid if both are complete, dashed otherwise."""
    for i in range(len(x) - 1):
        solid = bool(complete[i] and complete[i + 1])
        fig.add_trace(go.Scatter(
            x=[x[i], x[i + 1]], y=[y[i], y[i + 1]], mode="lines",
            line=dict(color=color, width=3 if solid else 2, dash="solid" if solid else "dash"),
            hoverinfo="skip", showlegend=False))


# ----------------------------------------------------------------------------
# Chart 1 - Trend
# ----------------------------------------------------------------------------
def trend_chart(monthly, by_category=None):
    """
    Monthly revenue. If `by_category` (a month x category table) is given,
    draws one line per category, otherwise one line for total revenue.
    Incomplete months: dashed line, hollow marker, and a small note.
    """
    fig = go.Figure()
    x = monthly["month_start"].tolist()
    complete = monthly["is_complete"].tolist()

    if by_category is None:
        y = monthly["revenue"].tolist()
        _add_segments(fig, x, y, complete, config.NAVY)
        full_hover = ("<b>%{x|%b %Y}</b><br>Revenue: %{y:,.0f}"
                      "<br>Transactions: %{customdata[0]:,}<br>Units: %{customdata[1]:,}<extra></extra>")
        part_hover = full_hover.replace("<extra>", "<br><i>Incomplete month</i><extra>")
        for flag, name, symbol, hover in ((True, "Complete month", "circle", full_hover),
                                          (False, "Incomplete month", "circle-open", part_hover)):
            sub = monthly[monthly["is_complete"] == flag]
            if sub.empty:
                continue
            fig.add_trace(go.Scatter(
                x=sub["month_start"], y=sub["revenue"], mode="markers", name=name,
                marker=dict(symbol=symbol, size=11, color=config.NAVY, line=dict(width=2, color=config.NAVY)),
                customdata=sub[["transactions", "units"]].to_numpy(), hovertemplate=hover))
        top = monthly["revenue"].tolist()
    else:
        symbols = ["circle" if c else "circle-open" for c in complete]
        for cat in by_category.index:
            y = by_category.loc[cat].fillna(0).tolist()
            color = config.CATEGORY_COLORS.get(cat, config.NAVY)
            _add_segments(fig, x, y, complete, color)
            fig.add_trace(go.Scatter(
                x=x, y=y, mode="markers", name=cat,
                marker=dict(symbol=symbols, size=10, color=color, line=dict(width=2, color=color)),
                hovertemplate="<b>%{x|%b %Y}</b><br>" + cat + ": %{y:,.0f}<extra></extra>"))
        top = by_category.fillna(0).max(axis=0).tolist()

    # A short note pointing at each incomplete month that actually has sales
    shown = 0
    for i, row in monthly.iterrows():
        if not row["is_complete"] and row["transactions"] > 0 and shown < 3:
            fig.add_annotation(
                x=row["month_start"], y=top[i], text=f"Incomplete month:<br>{plural(row['transactions'], 'transaction')}",
                showarrow=True, arrowhead=2, arrowcolor=config.MUTED, ax=0, ay=-48,
                font=dict(size=11, color=config.MUTED), bgcolor="white", bordercolor=config.GRID)
            shown += 1

    _style(fig, 400)
    fig.update_xaxes(tickmode="array", tickvals=x, tickformat="%b %Y", tickangle=-45)
    fig.update_yaxes(rangemode="tozero")
    return fig


# ----------------------------------------------------------------------------
# Chart 2 - Comparison by category
# ----------------------------------------------------------------------------
def category_chart(cats):
    fig = go.Figure(go.Bar(
        x=cats["product_category"], y=cats["revenue"],
        marker_color=[config.CATEGORY_COLORS.get(c, config.NAVY) for c in cats["product_category"]],
        text=[f"{r:,.0f}<br>{s:.1%}" for r, s in zip(cats["revenue"], cats["share"])],
        textposition="outside", cliponaxis=False,
        customdata=cats[["transactions", "units", "aov", "share"]].to_numpy(),
        hovertemplate=("<b>%{x}</b><br>Revenue: %{y:,.0f} (%{customdata[3]:.1%})"
                       "<br>Transactions: %{customdata[0]:,}<br>Units: %{customdata[1]:,}"
                       "<br>Avg order value: %{customdata[2]:,.0f}<extra></extra>")))
    _style(fig, 400)
    fig.update_layout(showlegend=False, bargap=0.4)
    fig.update_yaxes(range=[0, float(cats["revenue"].max()) * 1.22])
    return fig


# ----------------------------------------------------------------------------
# Chart 3 - Comparison by age group and gender
# ----------------------------------------------------------------------------
def age_gender_chart(summary):
    fig = go.Figure()
    for gender in ("Female", "Male"):
        sub = summary[summary["gender"] == gender]
        if sub.empty:
            continue
        fig.add_trace(go.Bar(
            name=gender, x=sub["age_group"].astype(str), y=sub["revenue"],
            marker_color=config.GENDER_COLORS[gender],
            text=sub["revenue"], texttemplate="%{y:,.0f}", textposition="outside",
            textfont=dict(size=10), cliponaxis=False,
            customdata=sub[["transactions", "aov"]].to_numpy(),
            hovertemplate=("<b>Age %{x}, " + gender + "</b><br>Revenue: %{y:,.0f}"
                           "<br>Transactions: %{customdata[0]:,}"
                           "<br>Avg order value: %{customdata[1]:,.0f}<extra></extra>")))
    _style(fig, 400)
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08)
    fig.update_xaxes(categoryorder="array", categoryarray=config.AGE_GROUP_ORDER, title_text="Age group")
    fig.update_yaxes(range=[0, float(summary["revenue"].max()) * 1.2])
    return fig


# ----------------------------------------------------------------------------
# Chart 4 - Relationship / drill-down: month x category heatmap
# ----------------------------------------------------------------------------
def heatmap_chart(matrix, monthly):
    labels = [lbl if comp else f"{lbl}<br>(incomplete)"
              for lbl, comp in zip(monthly["label"], monthly["is_complete"])]
    # Empty cells (no sales) become None so Plotly leaves them blank
    z = [[None if np.isnan(v) else float(v) for v in row] for row in matrix.to_numpy(dtype=float)]
    fig = go.Figure(go.Heatmap(
        z=z, x=labels, y=matrix.index.tolist(), zmin=0,
        colorscale=[[0, "#EAF2F5"], [1, "#5E9DB5"]],
        xgap=3, ygap=3, hoverongaps=False,
        texttemplate="%{z:,.0f}", textfont=dict(size=11, color=config.NAVY),
        colorbar=dict(title="Revenue", thickness=10, len=0.85),
        hovertemplate="<b>%{y}</b> in %{x}<br>Revenue: %{z:,.0f}<extra></extra>"))
    _style(fig, 400)
    fig.update_layout(showlegend=False)
    fig.update_yaxes(autorange="reversed", tickformat=None)
    fig.update_xaxes(tickangle=-45)
    return fig
