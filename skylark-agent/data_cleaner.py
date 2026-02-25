import pandas as pd
import re
from dateutil import parser as dateparser
from datetime import datetime


def rows_to_df(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows) if rows else pd.DataFrame()


def safe_parse_date(val):
    if not val or str(val).strip() in ["", "nan", "None", "-"]:
        return None
    try:
        return dateparser.parse(str(val), dayfirst=False).date()
    except Exception:
        return None


def safe_parse_number(val):
    if not val or str(val).strip() in ["", "nan", "None", "-"]:
        return None
    try:
        val = str(val).replace(",", "").replace("₹", "").replace("$", "").strip()
        if val.lower().endswith("k"):
            return float(val[:-1]) * 1000
        if val.lower().endswith("l"):  # Indian lakh
            return float(val[:-1]) * 100000
        if val.lower().endswith("cr"):  # crore
            return float(val[:-2]) * 10000000
        return float(val)
    except Exception:
        return None


def normalize_sector(val):
    if not val:
        return "Unknown"
    val = str(val).strip().title()
    # Normalize common variants
    mapping = {
        "Power": "Powerline",
        "Power Line": "Powerline",
        "Power Lines": "Powerline",
        "Mine": "Mining",
        "Mines": "Mining",
    }
    return mapping.get(val, val)


def normalize_status(val):
    if not val:
        return "Unknown"
    return str(val).strip().title()


def clean_work_orders(rows: list[dict]) -> pd.DataFrame:
    df = rows_to_df(rows)
    if df.empty:
        return df

    # Rename _name to deal name
    if "_name" in df.columns:
        df["Deal Name"] = df["_name"]

    # Date columns — try to find them by scanning column text values
    date_col_hints = ["date", "month"]
    for col in df.columns:
        if any(h in col.lower() for h in date_col_hints):
            df[col] = df[col].apply(safe_parse_date)

    # Number columns
    number_col_hints = ["amount", "value", "billed", "collected", "receivable", "quantity"]
    for col in df.columns:
        if any(h in col.lower() for h in number_col_hints):
            df[col] = df[col].apply(safe_parse_number)

    # Sector normalization
    for col in df.columns:
        if "sector" in col.lower():
            df[col] = df[col].apply(normalize_sector)

    # Status normalization
    for col in df.columns:
        if "status" in col.lower():
            df[col] = df[col].apply(normalize_status)

    return df


def clean_deals(rows: list[dict]) -> pd.DataFrame:
    df = rows_to_df(rows)
    if df.empty:
        return df

    if "_name" in df.columns:
        df["Deal Name"] = df["_name"]

    # Dates
    for col in df.columns:
        if "date" in col.lower():
            df[col] = df[col].apply(safe_parse_date)

    # Numbers
    for col in df.columns:
        if any(h in col.lower() for h in ["value", "amount", "deal"]):
            df[col] = df[col].apply(safe_parse_number)

    # Sector
    for col in df.columns:
        if "sector" in col.lower():
            df[col] = df[col].apply(normalize_sector)

    # Status / stage
    for col in df.columns:
        if "status" in col.lower() or "stage" in col.lower() or "probability" in col.lower():
            df[col] = df[col].apply(normalize_status)

    return df


def get_data_quality_notes(df: pd.DataFrame, name: str) -> str:
    if df.empty:
        return f"⚠️ No data loaded for {name}."
    total = len(df)
    notes = []
    for col in df.columns:
        null_pct = df[col].isna().mean()
        if null_pct > 0.3:
            notes.append(f"'{col}' is {int(null_pct*100)}% empty")
    if notes:
        return f"📋 **{name} data quality:** {total} records. Missing data in: {'; '.join(notes[:4])}."
    return f"✅ **{name}:** {total} records loaded, data quality looks good."
