# Power BI Dashboard — Design Specification & DAX Measures

**Customer & Marketing Analytics Platform | 2024**

---

## Dashboard Overview

The Power BI solution consists of **3 report pages** connected to the cleaned CSV outputs from the Python pipeline (`data/processed/`).

---

## Data Model

### Tables & Relationships

```
campaigns_clean    ──[campaign_id]──  ad_spend_clean
                   ──[campaign_id]──  conversions_clean
```

- **campaigns_clean**: dimension table (1 side)
- **ad_spend_clean**: fact table (many side)
- **conversions_clean**: fact table (many side)

### Calculated Columns

**ad_spend_clean**
```dax
CTR = DIVIDE([clicks], [impressions], 0)
```

**conversions_clean**
```dax
Conv Date = DATE(
    YEAR([conversion_timestamp]),
    MONTH([conversion_timestamp]),
    DAY([conversion_timestamp])
)
```

---

## DAX Measures

```dax
-- ── Core KPIs ─────────────────────────────────────────────────

Total Spend =
    SUM(ad_spend_clean[spend_usd])

Total Impressions =
    SUM(ad_spend_clean[impressions])

Total Clicks =
    SUM(ad_spend_clean[clicks])

Total Conversions =
    COUNT(conversions_clean[conversion_id])

Total Conversion Value =
    SUM(conversions_clean[conversion_value_usd])


-- ── Rate Metrics ─────────────────────────────────────────────

Avg CTR =
    DIVIDE(
        SUM(ad_spend_clean[clicks]),
        SUM(ad_spend_clean[impressions]),
        0
    )

Conversion Rate =
    DIVIDE(
        [Total Conversions],
        [Total Clicks],
        0
    )

Cost Per Result =
    DIVIDE(
        [Total Spend],
        [Total Conversions],
        BLANK()
    )

ROAS =
    DIVIDE(
        [Total Conversion Value],
        [Total Spend],
        0
    )


-- ── Data Quality KPIs ────────────────────────────────────────

Data Quality Score % =
VAR TotalRows      = COUNTROWS(ad_spend_clean)
VAR BadCTRRows     = CALCULATE(
                        COUNTROWS(ad_spend_clean),
                        ad_spend_clean[clicks] > ad_spend_clean[impressions]
                     )
VAR NegativeSpend  = CALCULATE(
                        COUNTROWS(ad_spend_clean),
                        ad_spend_clean[spend_usd] < 0
                     )
RETURN
    DIVIDE(TotalRows - BadCTRRows - NegativeSpend, TotalRows, 0) * 100


-- ── Period-over-Period ────────────────────────────────────────

Spend MoM % Change =
VAR CurrentSpend  = [Total Spend]
VAR PrevSpend     = CALCULATE([Total Spend], DATEADD('Date'[Date], -1, MONTH))
RETURN
    DIVIDE(CurrentSpend - PrevSpend, PrevSpend, BLANK())
```

---

## Report Pages

### Page 1 — Executive Summary
| Visual | Type | Fields |
|--------|------|--------|
| Total Spend | KPI Card | Total Spend |
| Avg CTR | KPI Card | Avg CTR |
| Conversion Rate | KPI Card | Conversion Rate |
| Cost-Per-Result | KPI Card | Cost Per Result |
| Spend by Channel | Donut Chart | channel, Total Spend |
| Monthly Trend | Line Chart | spend_date, Total Spend, Total Conversions |

### Page 2 — Campaign Performance
| Visual | Type | Fields |
|--------|------|--------|
| Campaign Table | Matrix | campaign_name, Total Spend, Avg CTR, Conversion Rate, Cost Per Result, ROAS |
| CTR by Campaign | Bar Chart | campaign_name, Avg CTR |
| Filter panel | Slicers | channel, campaign_objective, spend_date |

### Page 3 — Data Quality Monitor
| Visual | Type | Fields |
|--------|------|--------|
| Quality Score | Gauge | Data Quality Score % |
| Null counts | Table | Table, Column, Null Count |
| Flagged rows | Table | issue, count |
| Quality over time | Line | date, score |

---

## Data Refresh

- **Source:** CSV files from `data/processed/`
- **Recommended schedule:** Daily refresh after pipeline run
- **Gateway:** Not required for local files; use scheduled refresh via Power BI Gateway for team deployments

---

## Deployment Notes

1. Open Power BI Desktop
2. **Get Data → Text/CSV** → import all 3 files from `data/processed/`
3. Define relationships in Model view
4. Paste DAX measures into the Measure table
5. Build visuals per the spec above
6. Publish to Power BI Service for stakeholder access
