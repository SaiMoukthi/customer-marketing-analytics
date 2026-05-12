"""
01_data_collection.py
---------------------
Simulates collecting transactional data from multiple marketing sources.
Generates realistic synthetic datasets that mirror real-world ingestion patterns:
  - Campaign Events  (impressions, clicks, conversions)
  - Ad Spend         (daily spend by channel/platform)
  - CRM Conversions  (attributed revenue events)

Customer & Marketing Analytics Platform | 2024
"""

import os
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()
random.seed(42)
np.random.seed(42)

# ── Config ──────────────────────────────────────────────────────────────────
OUTPUT_DIR   = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
START_DATE   = datetime(2024, 1, 1)
END_DATE     = datetime(2024, 12, 31)
N_CAMPAIGNS  = 12
N_USERS      = 5_000
CHANNELS     = ["email", "paid_social", "paid_search", "display"]
PLATFORMS    = {"paid_social": "Meta", "paid_search": "Google",
                "display": "DV360", "email": "Mailchimp"}
OBJECTIVES   = ["awareness", "consideration", "conversion"]

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ── Helper: random date range ────────────────────────────────────────────────
def random_date(start: datetime, end: datetime) -> datetime:
    delta = end - start
    return start + timedelta(seconds=random.randint(0, int(delta.total_seconds())))


def date_range(start: datetime, end: datetime):
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


# ── 1. Campaigns master ──────────────────────────────────────────────────────
def generate_campaigns() -> pd.DataFrame:
    print("  [1/3] Generating campaigns master table…")
    records = []
    for i in range(1, N_CAMPAIGNS + 1):
        c_start = random_date(START_DATE, START_DATE + timedelta(days=180))
        c_end   = c_start + timedelta(days=random.randint(14, 90))
        records.append({
            "campaign_id":        f"CMP{i:03d}",
            "campaign_name":      f"{fake.bs().title()} Campaign {i}",
            "campaign_objective": random.choice(OBJECTIVES),
            "channel":            random.choice(CHANNELS),
            "start_date":         c_start.date(),
            "end_date":           min(c_end, END_DATE).date(),
            "budget_usd":         round(random.uniform(5_000, 80_000), 2),
        })
    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUTPUT_DIR, "campaigns.csv"), index=False)
    print(f"     → {len(df)} campaigns saved.")
    return df


# ── 2. Ad Spend (daily per campaign) ────────────────────────────────────────
def generate_ad_spend(campaigns: pd.DataFrame) -> pd.DataFrame:
    print("  [2/3] Generating daily ad spend records…")
    records = []
    for _, row in campaigns.iterrows():
        days_active = (row["end_date"] - row["start_date"]).days + 1
        daily_budget = row["budget_usd"] / max(days_active, 1)

        for day in date_range(
            datetime.combine(row["start_date"], datetime.min.time()),
            datetime.combine(row["end_date"],   datetime.min.time()),
        ):
            spend   = round(daily_budget * random.uniform(0.7, 1.1), 2)
            imp     = int(spend * random.uniform(400, 1200))
            clicks  = int(imp   * random.uniform(0.01, 0.06))
            # Introduce ~3% dirty rows: clicks slightly > impressions (to be caught by SQL)
            if random.random() < 0.03:
                clicks = imp + random.randint(1, 50)

            records.append({
                "spend_date":  day.date(),
                "campaign_id": row["campaign_id"],
                "channel":     row["channel"],
                "platform":    PLATFORMS[row["channel"]],
                "impressions": imp,
                "clicks":      clicks,
                "spend_usd":   spend,
                "currency":    "USD",
                "is_deleted":  False,
                "created_at":  day + timedelta(hours=23),
            })

    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUTPUT_DIR, "ad_spend.csv"), index=False)
    print(f"     → {len(df):,} spend rows saved.")
    return df


# ── 3. CRM Conversions ───────────────────────────────────────────────────────
def generate_conversions(campaigns: pd.DataFrame, ad_spend: pd.DataFrame) -> pd.DataFrame:
    print("  [3/3] Generating CRM conversion records…")
    user_ids = [f"USR{i:05d}" for i in range(1, N_USERS + 1)]
    conv_types = ["lead", "purchase", "sign_up"]
    records = []

    # Sample ~5 % of spend rows and attach a conversion event
    sample = ad_spend.sample(frac=0.05, random_state=42)
    for _, row in sample.iterrows():
        conv_ts = datetime.combine(row["spend_date"], datetime.min.time()) \
                  + timedelta(hours=random.randint(0, 23), minutes=random.randint(0, 59))
        conv_type = random.choice(conv_types)
        records.append({
            "conversion_id":       f"CV{fake.unique.random_int(min=100000, max=999999)}",
            "user_id":             random.choice(user_ids),
            "campaign_id":         row["campaign_id"],
            "conversion_type":     conv_type,
            "conversion_value_usd": round(random.uniform(10, 500), 2)
                                   if conv_type == "purchase" else 0.0,
            "conversion_timestamp": conv_ts,
            "attribution_model":   "last_click",
            "is_fraudulent":       False,
        })

    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUTPUT_DIR, "crm_conversions.csv"), index=False)
    print(f"     → {len(df):,} conversion rows saved.")
    return df


# ── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n🔄  DATA COLLECTION — generating synthetic source data\n")
    campaigns   = generate_campaigns()
    spend       = generate_ad_spend(campaigns)
    _           = generate_conversions(campaigns, spend)
    print("\n✅  Raw data written to data/raw/\n")
