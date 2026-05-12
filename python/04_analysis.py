"""
04_analysis.py
--------------
Campaign KPI analysis with Pandas.
Computes CTR, Conversion Rate, Cost-Per-Result, ROAS, and ROI.
Outputs summary tables and exports analysis-ready Excel file.

Customer & Marketing Analytics Platform | 2024
"""

import os
import pandas as pd
import numpy as np

PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")


def load_clean() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    campaigns   = pd.read_csv(os.path.join(PROC_DIR, "campaigns_clean.csv"),
                              parse_dates=["start_date", "end_date"])
    spend       = pd.read_csv(os.path.join(PROC_DIR, "ad_spend_clean.csv"),
                              parse_dates=["spend_date"])
    conversions = pd.read_csv(os.path.join(PROC_DIR, "conversions_clean.csv"),
                              parse_dates=["conversion_timestamp"])
    return campaigns, spend, conversions


# ── KPI Computation ─────────────────────────────────────────────────────────
def compute_kpis(spend: pd.DataFrame, conversions: pd.DataFrame,
                 campaigns: pd.DataFrame) -> pd.DataFrame:
    """Merge sources and compute all campaign KPIs."""

    # Daily spend aggregated
    spend_agg = (
        spend
        .groupby(["campaign_id", "channel"])
        .agg(
            impressions = ("impressions", "sum"),
            clicks      = ("clicks",      "sum"),
            spend_usd   = ("spend_usd",   "sum"),
        )
        .reset_index()
    )

    # Conversions aggregated
    conv_agg = (
        conversions
        .groupby("campaign_id")
        .agg(
            conversions       = ("conversion_id",        "count"),
            conversion_value  = ("conversion_value_usd", "sum"),
        )
        .reset_index()
    )

    # Merge
    df = spend_agg.merge(conv_agg, on="campaign_id", how="left").fillna(0)
    df = df.merge(campaigns[["campaign_id","campaign_name","campaign_objective"]], on="campaign_id", how="left")

    # KPIs
    df["ctr"]               = (df["clicks"]      / df["impressions"].replace(0, np.nan)).round(4)
    df["conversion_rate"]   = (df["conversions"]  / df["clicks"].replace(0, np.nan)).round(4)
    df["cost_per_result"]   = (df["spend_usd"]    / df["conversions"].replace(0, np.nan)).round(2)
    df["roas"]              = (df["conversion_value"] / df["spend_usd"].replace(0, np.nan)).round(2)

    # Derived: % of budget spent vs total
    total_spend = df["spend_usd"].sum()
    df["spend_share_pct"] = (df["spend_usd"] / total_spend * 100).round(1)

    return df.sort_values("spend_usd", ascending=False).reset_index(drop=True)


# ── Monthly trend ───────────────────────────────────────────────────────────
def monthly_trend(spend: pd.DataFrame, conversions: pd.DataFrame) -> pd.DataFrame:
    spend["month"] = spend["spend_date"].dt.to_period("M")
    monthly_spend  = (
        spend.groupby("month")
        .agg(impressions=("impressions","sum"), clicks=("clicks","sum"), spend_usd=("spend_usd","sum"))
        .reset_index()
    )

    conversions["month"] = conversions["conversion_timestamp"].dt.to_period("M")
    monthly_conv = (
        conversions.groupby("month")
        .agg(conversions=("conversion_id","count"), conv_value=("conversion_value_usd","sum"))
        .reset_index()
    )

    df = monthly_spend.merge(monthly_conv, on="month", how="left").fillna(0)
    df["ctr"]             = (df["clicks"] / df["impressions"].replace(0,np.nan)).round(4)
    df["conversion_rate"] = (df["conversions"] / df["clicks"].replace(0,np.nan)).round(4)
    df["cost_per_result"] = (df["spend_usd"] / df["conversions"].replace(0,np.nan)).round(2)
    return df


# ── Channel summary ──────────────────────────────────────────────────────────
def channel_summary(kpis: pd.DataFrame) -> pd.DataFrame:
    return (
        kpis.groupby("channel")
        .agg(
            total_spend     = ("spend_usd",        "sum"),
            total_clicks    = ("clicks",            "sum"),
            total_convs     = ("conversions",       "sum"),
            avg_ctr         = ("ctr",               "mean"),
            avg_conv_rate   = ("conversion_rate",   "mean"),
            avg_cpr         = ("cost_per_result",   "mean"),
        )
        .round(3)
        .reset_index()
        .sort_values("total_spend", ascending=False)
    )


# ── Export to Excel ──────────────────────────────────────────────────────────
def export_excel(kpis, monthly, channels) -> None:
    path = os.path.join(PROC_DIR, "campaign_analysis.xlsx")
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        kpis.to_excel(writer,    sheet_name="Campaign KPIs", index=False)
        monthly.to_excel(writer, sheet_name="Monthly Trend", index=False)
        channels.to_excel(writer,sheet_name="Channel Summary", index=False)
    print(f"  📊  Excel report saved: data/processed/campaign_analysis.xlsx")


# ── Print summary ────────────────────────────────────────────────────────────
def print_summary(kpis: pd.DataFrame, channels: pd.DataFrame) -> None:
    sep = "─" * 60
    print(f"\n{sep}")
    print(f"  CAMPAIGN PERFORMANCE SUMMARY")
    print(sep)
    print(f"  Total Spend:       ${kpis['spend_usd'].sum():>12,.2f}")
    print(f"  Total Impressions: {int(kpis['impressions'].sum()):>13,}")
    print(f"  Total Clicks:      {int(kpis['clicks'].sum()):>13,}")
    print(f"  Total Conversions: {int(kpis['conversions'].sum()):>13,}")
    avg_ctr  = kpis["ctr"].mean()
    avg_cvr  = kpis["conversion_rate"].mean()
    avg_cpr  = kpis["cost_per_result"].replace([np.inf, np.nan], 0).mean()
    print(f"  Avg CTR:           {avg_ctr:.2%}")
    print(f"  Avg Conversion Rate: {avg_cvr:.2%}")
    print(f"  Avg Cost-Per-Result: ${avg_cpr:,.2f}")
    print(f"{sep}\n")

    print("  TOP 5 CAMPAIGNS BY SPEND")
    print(sep)
    top5 = kpis.head(5)[["campaign_name","spend_usd","ctr","conversion_rate","cost_per_result"]]
    print(top5.to_string(index=False))
    print(f"\n{sep}\n")

    print("  CHANNEL BREAKDOWN")
    print(sep)
    print(channels.to_string(index=False))
    print(f"\n{sep}\n")


# ── Main ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n📈  CAMPAIGN KPI ANALYSIS\n")

    campaigns, spend, conversions = load_clean()

    kpis     = compute_kpis(spend, conversions, campaigns)
    monthly  = monthly_trend(spend, conversions)
    channels = channel_summary(kpis)

    print_summary(kpis, channels)
    export_excel(kpis, monthly, channels)

    # Also save CSVs for downstream consumption (Power BI, Chart.js)
    kpis.to_csv(   os.path.join(PROC_DIR, "kpis_by_campaign.csv"), index=False)
    monthly.to_csv(os.path.join(PROC_DIR, "kpis_monthly.csv"),     index=False)
    channels.to_csv(os.path.join(PROC_DIR,"kpis_by_channel.csv"),  index=False)

    print("✅  Analysis complete.\n")
