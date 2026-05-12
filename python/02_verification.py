"""
02_verification.py
------------------
Cross-checks records across sources for accuracy.
Mirrors the data verification workflow described in the project brief:
  ✓ Source-to-source reconciliation
  ✓ Referential integrity checks
  ✓ Metric range validation
  ✓ Data quality scoring

Customer & Marketing Analytics Platform | 2024
"""

import os
import sys
import pandas as pd
import numpy as np
from colorama import Fore, Style, init

init(autoreset=True)

RAW_DIR  = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
os.makedirs(PROC_DIR, exist_ok=True)

PASS = f"{Fore.GREEN}✓ PASS{Style.RESET_ALL}"
FAIL = f"{Fore.RED}✗ FAIL{Style.RESET_ALL}"
WARN = f"{Fore.YELLOW}⚠ WARN{Style.RESET_ALL}"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    print("\n📂  Loading raw data files…")
    campaigns   = pd.read_csv(os.path.join(RAW_DIR, "campaigns.csv"),
                              parse_dates=["start_date", "end_date"])
    spend       = pd.read_csv(os.path.join(RAW_DIR, "ad_spend.csv"),
                              parse_dates=["spend_date", "created_at"])
    conversions = pd.read_csv(os.path.join(RAW_DIR, "crm_conversions.csv"),
                              parse_dates=["conversion_timestamp"])
    print(f"  campaigns: {len(campaigns)} rows | spend: {len(spend):,} rows | "
          f"conversions: {len(conversions):,} rows")
    return campaigns, spend, conversions


# ── Check 1: Null completeness ──────────────────────────────────────────────
def check_nulls(df: pd.DataFrame, required_cols: list[str], name: str) -> dict:
    missing = {col: df[col].isna().sum() for col in required_cols if df[col].isna().sum() > 0}
    status  = PASS if not missing else FAIL
    print(f"  {status}  [{name}] Null completeness — {missing if missing else 'no nulls in required fields'}")
    return missing


# ── Check 2: Referential integrity ─────────────────────────────────────────
def check_referential_integrity(campaigns, spend, conversions) -> int:
    valid_ids      = set(campaigns["campaign_id"])
    orphan_spend   = spend[~spend["campaign_id"].isin(valid_ids)]
    orphan_convs   = conversions[~conversions["campaign_id"].isin(valid_ids)]
    total_orphans  = len(orphan_spend) + len(orphan_convs)

    status = PASS if total_orphans == 0 else WARN
    print(f"  {status}  Referential integrity — "
          f"{len(orphan_spend)} orphan spend rows | {len(orphan_convs)} orphan conversion rows")
    return total_orphans


# ── Check 3: Metric range sanity ───────────────────────────────────────────
def check_metric_ranges(spend: pd.DataFrame) -> pd.DataFrame:
    bad_rows = spend[
        (spend["clicks"] > spend["impressions"]) |
        (spend["spend_usd"] < 0) |
        (spend["impressions"] < 0)
    ].copy()
    bad_rows["issue"] = np.where(
        bad_rows["clicks"] > bad_rows["impressions"], "clicks_exceed_impressions",
        np.where(bad_rows["spend_usd"] < 0, "negative_spend", "negative_impressions")
    )
    status = PASS if len(bad_rows) == 0 else WARN
    print(f"  {status}  Metric range check — {len(bad_rows)} anomalous spend rows detected")
    if len(bad_rows) > 0:
        bad_rows.to_csv(os.path.join(PROC_DIR, "flagged_spend_rows.csv"), index=False)
        print(f"         → Flagged rows saved to data/processed/flagged_spend_rows.csv")
    return bad_rows


# ── Check 4: Date range conformity ────────────────────────────────────────
def check_date_ranges(spend: pd.DataFrame, conversions: pd.DataFrame) -> int:
    out_spend = spend[
        (spend["spend_date"] < "2024-01-01") | (spend["spend_date"] > "2024-12-31")
    ]
    out_conv  = conversions[
        (conversions["conversion_timestamp"].dt.date < pd.Timestamp("2024-01-01").date()) |
        (conversions["conversion_timestamp"].dt.date > pd.Timestamp("2024-12-31").date())
    ]
    total_out = len(out_spend) + len(out_conv)
    status = PASS if total_out == 0 else WARN
    print(f"  {status}  Date range conformity — {total_out} out-of-range records")
    return total_out


# ── Check 5: Cross-source click/conversion funnel logic ───────────────────
def check_funnel_logic(spend: pd.DataFrame, conversions: pd.DataFrame) -> int:
    spend_agg = spend.groupby(["campaign_id", "spend_date"])["clicks"].sum().reset_index()
    conv_agg  = (
        conversions
        .assign(conv_date=conversions["conversion_timestamp"].dt.date)
        .groupby(["campaign_id", "conv_date"])
        .size()
        .reset_index(name="conversions")
        .rename(columns={"conv_date": "spend_date"})
    )
    spend_agg["spend_date"] = pd.to_datetime(spend_agg["spend_date"]).dt.date
    conv_agg["spend_date"]  = pd.to_datetime(conv_agg["spend_date"]).dt.date

    merged    = spend_agg.merge(conv_agg, on=["campaign_id", "spend_date"], how="left").fillna(0)
    violations = merged[merged["conversions"] > merged["clicks"]]
    status = PASS if len(violations) == 0 else WARN
    print(f"  {status}  Funnel logic (conv ≤ clicks) — {len(violations)} violations")
    return len(violations)


# ── Data Quality Score ──────────────────────────────────────────────────────
def compute_quality_score(results: dict, total_rows: int) -> float:
    total_issues = sum(results.values())
    score = max(0.0, round((1 - total_issues / max(total_rows, 1)) * 100, 2))
    colour = Fore.GREEN if score >= 95 else Fore.YELLOW if score >= 85 else Fore.RED
    print(f"\n  {colour}📊  Data Quality Score: {score}%{Style.RESET_ALL}")
    return score


# ── Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n🔍  DATA VERIFICATION — cross-checking all sources\n")

    campaigns, spend, conversions = load_data()
    print()

    results = {}

    # Run checks
    null_issues  = check_nulls(campaigns, ["campaign_id","channel","start_date"], "campaigns")
    null_issues2 = check_nulls(spend, ["campaign_id","spend_date","clicks","impressions","spend_usd"], "ad_spend")
    results["null_issues"] = sum(null_issues.values()) + sum(null_issues2.values())

    results["orphans"]       = check_referential_integrity(campaigns, spend, conversions)
    bad_rows                  = check_metric_ranges(spend)
    results["metric_errors"] = len(bad_rows)
    results["date_errors"]   = check_date_ranges(spend, conversions)
    results["funnel_errors"] = check_funnel_logic(spend, conversions)

    total_rows = len(spend) + len(conversions)
    score = compute_quality_score(results, total_rows)

    # Persist quality report
    report = pd.DataFrame([{
        "run_timestamp": pd.Timestamp.now(),
        "total_spend_rows": len(spend),
        "total_conversion_rows": len(conversions),
        **results,
        "data_quality_score_pct": score,
    }])
    report.to_csv(os.path.join(PROC_DIR, "verification_report.csv"), index=False)
    print(f"\n  📄  Verification report saved to data/processed/verification_report.csv")
    print("\n✅  Verification complete.\n")
