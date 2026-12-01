"""
ui.py - page styling and small HTML building blocks (header, KPI strip, insight cards).

Tip for beginners: Streamlit shows HTML only when we pass unsafe_allow_html=True.
The HTML below contains no user input, so it is safe here.
IMPORTANT: the HTML strings are written on one line each, because Markdown
treats lines that start with 4 spaces as code blocks.
"""
import streamlit as st

import config
import data_utils as du

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
.block-container {{ padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1400px; }}
.dash-header {{ background: {config.NAVY}; color: #fff; border-radius: 10px; padding: 22px 28px; margin-bottom: 14px;
  font-family: {config.FONT}; }}
.dash-title {{ font-size: 1.75rem; font-weight: 800; letter-spacing: -0.01em; line-height: 1.2; }}
.dash-sub {{ font-size: 0.95rem; color: #C9D1E4; margin-top: 4px; }}
.kpi-strip {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); background: #fff;
  border: 1px solid {config.GRID}; border-radius: 10px; margin: 6px 0 18px 0; font-family: {config.FONT}; }}
.kpi-cell {{ padding: 16px 20px; border-left: 1px solid {config.GRID}; }}
.kpi-cell:first-child {{ border-left: none; }}
.kpi-label {{ font-size: 0.85rem; font-weight: 600; color: {config.MUTED}; }}
.kpi-value {{ font-size: 2rem; font-weight: 800; color: {config.NAVY}; line-height: 1.15; margin: 4px 0; }}
.kpi-sub {{ font-size: 0.8rem; color: {config.MUTED}; }}
.kpi-sub.up {{ color: {config.UP}; font-weight: 600; }}
.kpi-sub.down {{ color: {config.DOWN}; font-weight: 600; }}
.panel-title {{ font-size: 1.05rem; font-weight: 700; color: {config.NAVY}; margin: 0; font-family: {config.FONT}; }}
.panel-caption {{ font-size: 0.85rem; color: {config.MUTED}; margin: 2px 0 8px 0; font-family: {config.FONT}; }}
.section-title {{ font-size: 1.25rem; font-weight: 800; color: {config.NAVY}; margin: 18px 0 2px 0; font-family: {config.FONT}; }}
.insight-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(330px, 1fr)); gap: 12px; margin-top: 8px; }}
.insight {{ background: {config.PANEL}; border-radius: 8px; border-left: 4px solid {config.MUTED}; padding: 12px 16px;
  font-family: {config.FONT}; }}
.insight.highlight {{ border-left-color: {config.CATEGORY_COLORS['Electronics']}; }}
.insight.watch {{ border-left-color: {config.CATEGORY_COLORS['Clothing']}; }}
.insight.note {{ border-left-color: {config.MUTED}; }}
.insight-title {{ font-weight: 700; color: {config.NAVY}; margin-bottom: 2px; }}
.insight-text {{ font-size: 0.9rem; color: {config.NAVY}; line-height: 1.45; }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def header(df_all):
    start, end = df_all["date"].min(), df_all["date"].max()
    sub = f"{len(df_all):,} retail transactions from {du.fmt_date(start)} to {du.fmt_date(end)}. Revenue, categories and customer segments at a glance."
    st.markdown(f'<div class="dash-header"><div class="dash-title">Retail Performance Dashboard</div>'
                f'<div class="dash-sub">{sub}</div></div>', unsafe_allow_html=True)


def kpi_strip(cards):
    """cards = list of (label, value, sub_text, kind) where kind is 'up', 'down' or ''."""
    cells = "".join(
        f'<div class="kpi-cell"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div>'
        f'<div class="kpi-sub {kind}">{sub}</div></div>'
        for label, value, sub, kind in cards)
    st.markdown(f'<div class="kpi-strip">{cells}</div>', unsafe_allow_html=True)


def growth_text(g):
    """Turn a growth dict into ('▲ 28.0% in Dec 2023 vs Nov 2023', 'up')."""
    if g is None:
        return "Growth needs two consecutive full months", ""
    arrow, kind = ("▲", "up") if g["pct"] >= 0 else ("▼", "down")
    return f"{arrow} {abs(g['pct']):.1%} in {g['label']} vs {g['prev_label']}", kind


def panel_title(title, caption=""):
    st.markdown(f'<div class="panel-title">{title}</div><div class="panel-caption">{caption}</div>',
                unsafe_allow_html=True)


def section_title(title, caption=""):
    st.markdown(f'<div class="section-title">{title}</div><div class="panel-caption">{caption}</div>',
                unsafe_allow_html=True)


def insight_grid(items):
    cards = "".join(
        f'<div class="insight {i["kind"]}"><div class="insight-title">{i["title"]}</div>'
        f'<div class="insight-text">{i["text"]}</div></div>' for i in items)
    st.markdown(f'<div class="insight-grid">{cards}</div>', unsafe_allow_html=True)
