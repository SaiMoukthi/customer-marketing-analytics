"""
03_cleaning.py
--------------
Deduplication, standardisation, and methodology-guideline enforcement.
Outputs clean, analysis-ready datasets to data/processed/.

Customer & Marketing Analytics Platform | 2024
"""

import os
import pandas as pd
import numpy as np

RAW_DIR  = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
os.makedirs(PROC_DIR, exist_ok=True)


# ── Helpers ─────────────────────────────────────────────────────────────────
def log(msg: str) -> None:
    print(f"  {msg}")


def shape_report(label: str, before: int, after: int) -> None:
    removed = before - after
    pct     = removed / max(before, 1) * 100
    log(f"[{label}] {before:,} → {after:,} rows  ({removed:,} removed, {pct:.1f}%)")


# ── 1. Clean Campaigns ────────────────────────────────────────────────────
def clean_campaigns(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)

    # Strip whitespace from string columns
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    # Standardise channel to lowercase
    df["channel"] = df["channel"].str.lower()

    # Enforce campaign_objective vocabulary
    valid_objectives = {"awareness", "consideration", "conversion"}
    df = df[df["campaign_objective"].isin(valid_objectives)].copy()

    # Remove rows where end_date < start_date (invalid campaign window)
    df["start_date"] = pd.to_datetime(df["start_date"])
    df["end_date"]   = pd.to_datetime(df["end_date"])
    df = df[df["end_date"] >= df["start_date"]].copy()

    shape_report("campaigns", before, len(df))
    return df.reset_index(drop=True)


# ── 2. Clean Ad Spend ─────────────────────────────────────────────────────
def clean_ad_spend(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)

    # Remove soft-deleted rows
    df = df[df["is_deleted"] == False].copy()

    # Remove rows with negative spend or impressions
    df = df[(df["spend_usd"] >= 0) & (df["impressions"] >= 0)].copy()

    # Fix clicks > impressions: cap clicks at impressions value
    mask            = df["clicks"] > df["impressions"]
    n_capped        = mask.sum()
    df.loc[mask, "clicks"] = df.loc[mask, "impressions"]
    log(f"[ad_spend] Capped clicks to impressions on {n_capped} rows")

    # Deduplication: keep latest record for same campaign+date+channel+platform
    df["spend_date"] = pd.to_datetime(df["spend_date"])
    df = (
        df
        .sort_values("created_at", ascending=False)
        .drop_duplicates(subset=["campaign_id", "spend_date", "channel", "platform"])
        .sort_values(["spend_date", "campaign_id"])
    )

    shape_report("ad_spend", before, len(df))
    return df.reset_index(drop=True)


# ── 3. Clean CRM Conversions ─────────────────────────────────────────────
def clean_conversions(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)

    # Drop fraudulent events
    df = df[df["is_fraudulent"] == False].copy()

    # Keep only last_click attribution (methodology guideline)
    df = df[df["attribution_model"] == "last_click"].copy()

    # Remove negative conversion values
    df = df[df["conversion_value_usd"] >= 0].copy()

    # Deduplication: same user + campaign + conversion_type within 30 min → keep first
    df["conversion_timestamp"] = pd.to_datetime(df["conversion_timestamp"])
    df = df.sort_values("conversion_timestamp")
    df["time_diff"] = (
        df.groupby(["user_id", "campaign_id", "conversion_type"])["conversion_timestamp"]
        .diff()
        .dt.total_seconds()
        .fillna(9999)
    )
    df = df[df["time_diff"] > 1800].drop(columns=["time_diff"]).copy()

    shape_report("crm_conversions", before, len(df))
    return df.reset_index(drop=True)


# ── 4. Enforce methodology: filter to analysis window ────────────────────
def apply_date_filter(df: pd.DataFrame, date_col: str) -> pd.DataFrame:
    before = len(df)
    df[date_col] = pd.to_datetime(df[date_col])
    df = df[
        (df[date_col] >= "2024-01-01") &
        (df[date_col] <= "2024-12-31")
    ].copy()
    shape_report(f"date_filter({date_col})", before, len(df))
    return df


# ── Main ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n🧹  DATA CLEANING — deduplication & methodology enforcement\n")

    campaigns   = pd.read_csv(os.path.join(RAW_DIR, "campaigns.csv"))
    spend       = pd.read_csv(os.path.join(RAW_DIR, "ad_spend.csv"))
    conversions = pd.read_csv(os.path.join(RAW_DIR, "crm_conversions.csv"))

    # Clean each source
    clean_camp  = clean_campaigns(campaigns)
    clean_spend = clean_ad_spend(spend)
    clean_conv  = clean_conversions(conversions)

    # Apply analysis window filter
    clean_spend = apply_date_filter(clean_spend, "spend_date")
    clean_conv  = apply_date_filter(clean_conv,  "conversion_timestamp")

    # Save cleaned files
    clean_camp.to_csv( os.path.join(PROC_DIR, "campaigns_clean.csv"),   index=False)
    clean_spend.to_csv(os.path.join(PROC_DIR, "ad_spend_clean.csv"),    index=False)
    clean_conv.to_csv( os.path.join(PROC_DIR, "conversions_clean.csv"), index=False)

    print(f"\n✅  Cleaned files saved to data/processed/\n")
    print(f"   campaigns_clean.csv   → {len(clean_camp):,} rows")
    print(f"   ad_spend_clean.csv    → {len(clean_spend):,} rows")
    print(f"   conversions_clean.csv → {len(clean_conv):,} rows\n")
