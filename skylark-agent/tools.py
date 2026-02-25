import pandas as pd
from datetime import datetime, date
import json


def get_current_quarter_bounds():
    today = date.today()
    q = (today.month - 1) // 3 + 1
    start_month = (q - 1) * 3 + 1
    start = date(today.year, start_month, 1)
    end_month = start_month + 2
    end_day = 31 if end_month in [1,3,5,7,8,10,12] else 30
    end = date(today.year, end_month, min(end_day, 31))
    return start, end


# ── DEALS TOOLS ──────────────────────────────────────────────────────────────

def pipeline_summary(deals_df: pd.DataFrame, sector: str = None, stage: str = None, quarter: str = None) -> str:
    if deals_df.empty:
        return "No deals data available."

    df = deals_df.copy()

    # Find key columns dynamically
    value_col = next((c for c in df.columns if "value" in c.lower()), None)
    sector_col = next((c for c in df.columns if "sector" in c.lower()), None)
    stage_col = next((c for c in df.columns if "stage" in c.lower()), None)
    status_col = next((c for c in df.columns if "status" in c.lower() and "deal" in c.lower()), None)
    prob_col = next((c for c in df.columns if "probability" in c.lower()), None)
    date_col = next((c for c in df.columns if "tentative" in c.lower() or "close" in c.lower()), None)

    # Filters
    if sector and sector_col:
        df = df[df[sector_col].str.lower().str.contains(sector.lower(), na=False)]
    if stage and stage_col:
        df = df[df[stage_col].str.lower().str.contains(stage.lower(), na=False)]
    if quarter == "current" and date_col:
        start, end = get_current_quarter_bounds()
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df = df[(df[date_col].dt.date >= start) & (df[date_col].dt.date <= end)]

    total_deals = len(df)
    if total_deals == 0:
        return f"No deals found matching the filters (sector={sector}, stage={stage})."

    total_value = df[value_col].sum() if value_col else None
    open_deals = df[df[status_col].str.lower() == "open"].shape[0] if status_col else "N/A"

    # Stage breakdown
    stage_breakdown = ""
    if stage_col:
        stage_counts = df[stage_col].value_counts().head(6)
        stage_breakdown = "\n".join([f"  - {s}: {n} deals" for s, n in stage_counts.items()])

    # Probability breakdown
    prob_breakdown = ""
    if prob_col:
        prob_counts = df[prob_col].value_counts()
        prob_breakdown = "\n".join([f"  - {p}: {n}" for p, n in prob_counts.items()])

    value_str = f"₹{total_value:,.0f}" if total_value else "N/A"

    return f"""**Pipeline Summary** (Filters: sector={sector or 'All'}, stage={stage or 'All'}, quarter={quarter or 'All'})
- Total deals: {total_deals}
- Open deals: {open_deals}
- Total pipeline value: {value_str}

**By Stage:**
{stage_breakdown or '  N/A'}

**By Closure Probability:**
{prob_breakdown or '  N/A'}
"""


def sector_performance(deals_df: pd.DataFrame) -> str:
    if deals_df.empty:
        return "No deals data available."

    df = deals_df.copy()
    sector_col = next((c for c in df.columns if "sector" in c.lower()), None)
    value_col = next((c for c in df.columns if "value" in c.lower()), None)

    if not sector_col:
        return "Sector column not found in deals data."

    grouped = df.groupby(sector_col)
    result = []
    for sector, group in grouped:
        count = len(group)
        val = group[value_col].sum() if value_col else None
        val_str = f"₹{val:,.0f}" if val else "N/A"
        result.append(f"  - **{sector}**: {count} deals, total value {val_str}")

    return "**Sector Performance (Deals):**\n" + "\n".join(result)


# ── WORK ORDER TOOLS ──────────────────────────────────────────────────────────

def work_orders_summary(wo_df: pd.DataFrame, sector: str = None, status: str = None) -> str:
    if wo_df.empty:
        return "No work orders data available."

    df = wo_df.copy()
    sector_col = next((c for c in df.columns if "sector" in c.lower()), None)
    status_col = next((c for c in df.columns if "execution" in c.lower() and "status" in c.lower()), None)
    value_col = next((c for c in df.columns if "amount" in c.lower() and "excl" in c.lower() and "billed" not in c.lower()), None)
    billing_col = next((c for c in df.columns if "billing status" in c.lower()), None)

    if sector and sector_col:
        df = df[df[sector_col].str.lower().str.contains(sector.lower(), na=False)]
    if status and status_col:
        df = df[df[status_col].str.lower().str.contains(status.lower(), na=False)]

    total = len(df)
    if total == 0:
        return f"No work orders found for filters (sector={sector}, status={status})."

    total_value = df[value_col].sum() if value_col else None

    # Status breakdown
    status_breakdown = ""
    if status_col:
        counts = df[status_col].value_counts().head(8)
        status_breakdown = "\n".join([f"  - {s}: {n}" for s, n in counts.items()])

    # Billing breakdown
    billing_breakdown = ""
    if billing_col:
        counts = df[billing_col].value_counts().head(6)
        billing_breakdown = "\n".join([f"  - {s}: {n}" for s, n in counts.items()])

    value_str = f"₹{total_value:,.0f}" if total_value else "N/A"

    return f"""**Work Orders Summary** (sector={sector or 'All'}, status={status or 'All'})
- Total work orders: {total}
- Total contract value: {value_str}

**By Execution Status:**
{status_breakdown or '  N/A'}

**By Billing Status:**
{billing_breakdown or '  N/A'}
"""


def overdue_work_orders(wo_df: pd.DataFrame) -> str:
    if wo_df.empty:
        return "No work orders data available."

    df = wo_df.copy()
    today = date.today()

    end_col = next((c for c in df.columns if "end" in c.lower() and "date" in c.lower()), None)
    status_col = next((c for c in df.columns if "execution" in c.lower() and "status" in c.lower()), None)

    if not end_col:
        return "No end date column found to check for overdue orders."

    df[end_col] = pd.to_datetime(df[end_col], errors="coerce")
    overdue = df[df[end_col].dt.date < today]

    if status_col:
        overdue = overdue[~overdue[status_col].str.lower().isin(["completed", "closed", "done"])]

    count = len(overdue)
    if count == 0:
        return "✅ No overdue work orders found."

    names = overdue["_name"].head(5).tolist() if "_name" in overdue.columns else []
    return f"⚠️ **{count} potentially overdue work orders** (end date passed, not completed).\nExamples: {', '.join(names)}"


# ── LEADERSHIP UPDATE ─────────────────────────────────────────────────────────

def leadership_update(deals_df: pd.DataFrame, wo_df: pd.DataFrame) -> str:
    today = datetime.today().strftime("%B %d, %Y")

    pipeline = pipeline_summary(deals_df)
    sectors = sector_performance(deals_df)
    ops = work_orders_summary(wo_df)
    overdue = overdue_work_orders(wo_df)

    return f"""## 📊 Leadership Update — {today}

---

### 🔵 Pipeline Health
{pipeline}

---

### 🟢 Sector Performance
{sectors}

---

### 🟡 Operations Overview
{ops}

---

### 🔴 Flags & Risks
{overdue}

---

*Data sourced live from Monday.com. Some fields may have missing values — treat figures as indicative.*
"""
