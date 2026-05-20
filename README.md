# Retail Sales Performance Analysis System

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.0-150458?style=flat&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-1.24-013243?style=flat&logo=numpy&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-optional-4169E1?style=flat&logo=postgresql&logoColor=white)
![Tableau](https://img.shields.io/badge/Tableau-Dashboard-E97627?style=flat&logo=tableau&logoColor=white)

End-to-end Python & SQL analytics pipeline — ETL, feature engineering, and EDA visualisations across a 105,000-row synthetic retail dataset.

# Overview
This project simulates a real-world retail analytics workflow:

- Ingests raw transactional data from CSV or PostgreSQL
- Transforms it through a modular ETL pipeline using Pandas and SQL
- Engineers features with NumPy — moving averages, profit margin scores, and RFM customer metrics
- Visualises key business insights across revenue trends, seasonality, category performance, and customer behaviour


# Sample Outputs
Revenue Trend with Moving Averages
![Revenue Timeseries](assets/01_revenue_timeseries.png)

Daily revenue smoothed with 7-day, 30-day, and 90-day moving averages to surface underlying growth trends and seasonal cycles.


Seasonal Revenue Heatmap
![Seasonal Heatmap](assets/02_seasonal_heatmap.png)

Month × Category breakdown revealing Q4 holiday spikes in Electronics and consistent Food & Beverage performance year-round.


Category Performance
![Category Performance](assets/03_category_performance.png)

Side-by-side comparison of total revenue and profit margin % per category — highlighting where revenue volume and profitability diverge.


Revenue by Region & Quarter
![Region Quarter](assets/04_region_quarter.png)

Quarterly revenue by region exposing West coast Q2 summer peaks and North region Q4 dominance.


Sales Channel Effectiveness
![Channel Performance](assets/05_channel_performance.png)

Channel breakdown across total revenue, average order value, and return rates — Online leads revenue, In-Store leads AOV.


Customer RFM Distribution
![RFM Distribution](assets/06_rfm_distribution.png)

Recency, Frequency, and Monetary distributions across 18,900+ customers, used to build quintile-scored RFM segments.


## Tech Stack

| Layer | Tools |
|---|---|
| Data generation | Python, NumPy |
| Extraction | Pandas, SQLAlchemy |
| Transformation | Pandas — joins, aggregations, window functions |
| Feature engineering | NumPy — moving averages, margin scoring, RFM |
| Visualisation | Matplotlib, Seaborn |
| Database | PostgreSQL (optional — SQLite works too) |
| Dashboard | Tableau |

## Project Structure
```
retail-sales-analysis/
├── assets/                    # Chart outputs rendered in this README
├── data/
│   └── generate_data.py       # Synthetic 105k-row dataset generator
├── sql/
│   ├── schema.sql              # PostgreSQL table definitions + indexes
│   └── queries.sql             # Analytical queries with JOINs & window functions
├── src/
│   ├── extract.py              # CSV & DB data loading
│   ├── transform.py            # Cleaning, aggregations, pipeline
│   ├── features.py             # Moving averages, margin scores, RFM
│   └── visualize.py            # All Matplotlib/Seaborn charts
├── outputs/                    # Pipeline-generated files (gitignored)
├── main.py                     # Full pipeline entry point
├── requirements.txt
└── README.md
```


## Quick Start

```bash
# 1. Clone & install
git clone https://github.com/manveer08212/retail-sales-analysis.git
cd retail-sales-analysis
pip install -r requirements.txt

# 2. Generate the dataset
python data/generate_data.py

# 3. Run the full pipeline
python main.py

# 4. ETL only (skip charts)
python main.py --no-viz

# 5. Push results to PostgreSQL
python main.py --db "postgresql://user:pass@localhost:5432/retail_db"
```

## Runs in Google Colab

```python
!unzip retail-sales-analysis.zip
%cd retail-sales-analysis
!pip install -r requirements.txt
!python data/generate_data.py
!python main.py

from IPython.display import Image, display
import glob
for path in sorted(glob.glob("outputs/*.png")):
    display(Image(path))
```

## Key Engineering Details
**ETL Pipeline (src/transform.py)**
Cleans raw data, derives time dimensions (year, quarter, month, week, weekend flag), and computes aggregations that mirror the SQL queries — monthly trends with running totals, category rankings, channel effectiveness, and seasonal breakdowns.

**Feature Engineering (src/features.py)**

- Rolling moving averages (7/30/90-day) computed with NumPy to smooth revenue noise
- Profit margin normalised to a 0–100 score via MinMax scaling, bucketed into High/Medium/Low tiers
- RFM scoring: each customer scored 1–5 per quintile across Recency, Frequency, and Monetary value

**SQL Layer (sql/queries.sql)**
Six analytical queries against a normalised PostgreSQL schema using RANK(), DENSE_RANK(), SUM() OVER() running totals, and 30-day rolling averages via ROWS BETWEEN window frames.

## Connecting Tableau

- Run `python main.py` to generate CSVs in `outputs/`
- Tableau Desktop → **Connect → Text File** → select any CSV in `outputs/`
- Or connect directly to PostgreSQL using your connection string
- Recommended dimensions: `region`, `category`, `channel`, `customer_segment`
- Recommended measures: `revenue`, `profit`, `gross_margin_pct`, `quantity`