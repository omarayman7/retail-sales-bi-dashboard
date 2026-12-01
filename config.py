"""
config.py - one place for every setting (paths, colours, fixed lists).
Change a colour or a rule here and the whole dashboard follows.
"""
from pathlib import Path

# ---- File paths (relative to this file, so the project works on any computer) ----
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "retail_sales_cleaned.csv"

# ---- Columns the cleaned CSV must contain (the 14 columns we approved) ----
REQUIRED_COLUMNS = [
    "transaction_id", "date", "customer_id", "gender", "age",
    "product_category", "quantity", "price_per_unit", "total_amount",
    "year", "month", "year_month", "age_group", "total_mismatch_flag",
]

# ---- Colour palette ----
NAVY = "#1F2A44"      # headings, main line, header banner
MUTED = "#6B7690"     # secondary text
GRID = "#E3E8EF"      # thin lines and borders
PANEL = "#F5F7FA"     # light grey fills
UP = "#1E8E5A"        # growth (green)
DOWN = "#C8452B"      # decline (red)

# Each product category keeps the SAME colour in every chart
CATEGORY_COLORS = {
    "Electronics": "#1B998B",  # teal
    "Clothing": "#E9A03B",     # amber
    "Beauty": "#E4572E",       # coral
}
GENDER_COLORS = {"Female": "#4C6EA8", "Male": NAVY}

AGE_GROUP_ORDER = ["18-25", "26-35", "36-45", "46-55", "56-64"]

# Items priced at or above this value count as "premium" in the insights
PREMIUM_PRICE_THRESHOLD = 300

# Smallest number of transactions a group needs before we compare it in an insight
MIN_GROUP_SIZE = 10

FONT = "Manrope, 'Segoe UI', Arial, sans-serif"
