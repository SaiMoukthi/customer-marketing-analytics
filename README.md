# 📊 Customer & Marketing Analytics Platform

> **Stack:** Python · SQL · Pandas · Power BI · Chart.js · MS Excel  
> **Year:** 2024

A full-cycle analytics platform for marketing campaign performance — covering data collection, verification, KPI dashboarding, and executive reporting.

---

## 🗂️ Repository Structure

```
customer-marketing-analytics/
│
├── data/
│   ├── raw/                    # Simulated raw transactional data (CSV)
│   └── processed/              # Cleaned & verified data outputs
│
├── sql/
│   ├── 01_data_extraction.sql  # Multi-source data extraction queries
│   ├── 02_deduplication.sql    # Duplicate detection & removal
│   └── 03_validation_checks.sql# Data quality validation rules
│
├── python/
│   ├── 01_data_collection.py   # Data ingestion from multiple sources
│   ├── 02_verification.py      # Cross-checking & accuracy validation
│   ├── 03_cleaning.py          # Deduplication & methodology guidelines
│   └── 04_analysis.py          # Campaign KPI analysis with Pandas
│
├── notebooks/
│   └── full_pipeline.ipynb     # End-to-end walkthrough notebook
│
├── charts/
│   ├── index.html              # Chart.js interactive dashboard
│   └── data.js                 # Chart data module
│
├── powerbi/
│   └── dashboard_spec.md       # Power BI dashboard design & DAX measures
│
├── reports/
│   └── campaign_analysis_report.md  # Executive summary report
│
└── README.md
```

---

## 🎯 Project Objectives

| Objective | Approach |
|-----------|----------|
| Collect & verify transactional data | SQL extraction + Python cross-validation |
| Remove duplicates & enforce methodology | Pandas deduplication pipeline |
| Track CTR, conversion rate, cost-per-result | Power BI dashboards with real-time KPIs |
| Enable stakeholder decision-making | Interactive charts (Chart.js) + executive reports |

---

## 📈 Key KPIs Tracked

- **CTR** (Click-Through Rate)
- **Conversion Rate**
- **Cost-Per-Result** (CPR)
- **Data Quality Score** (duplicate rate, completeness %)
- **Campaign ROI**

---

## 🔄 Pipeline Overview

```
[Multiple Data Sources]
        │
        ▼
[SQL: Extract & Query]  ──→  raw/
        │
        ▼
[Python: Cross-check & Verify]
        │
        ▼
[Pandas: Clean, Deduplicate, Standardise]  ──→  processed/
        │
        ▼
[Analysis: KPI Computation]
        │
        ├──→  [Power BI Dashboard]
        ├──→  [Chart.js Web Dashboard]
        └──→  [MS Word / Exec Report]
```

---

## 🚀 Getting Started

### Prerequisites
```bash
pip install -r requirements.txt
```

### Run the pipeline
```bash
# Step 1: Generate sample data
python python/01_data_collection.py

# Step 2: Verify & cross-check
python python/02_verification.py

# Step 3: Clean data
python python/03_cleaning.py

# Step 4: Run analysis
python python/04_analysis.py
```

### View the Chart.js Dashboard
Open `charts/index.html` in any browser — no server needed.

---

## 📂 Data Notes

All data in `data/raw/` is **synthetically generated** for demonstration purposes using realistic distributions. No real customer or transaction data is included.

---

## 📄 License

MIT License — see `LICENSE` for details.
