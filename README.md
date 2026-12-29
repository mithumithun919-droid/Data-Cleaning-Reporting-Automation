# Data Cleaning & Reporting Automation
### Thiranex Data Analytics Internship — Task 04

A reproducible Python workflow that ingests a messy sales-orders file, profiles data quality, standardizes fields, handles missing and invalid values, removes duplicate orders, creates analysis-ready data, and generates an Excel report plus a self-contained HTML dashboard.

> **Dataset note:** The included sales-order dataset is synthetic and created for this internship demonstration. It contains intentionally introduced missing values, duplicate rows, inconsistent text casing/spacing, invalid quantities/prices, and out-of-range discounts. It is not real customer or company data.

## Project outcomes
- Raw and cleaned CSV files with a documented, repeatable pipeline.
- Data-quality summary with issue counts and cleaning actions.
- Automated Excel workbook with KPI summary, regional/channel/product summaries, and cleaned records.
- Interactive, offline HTML dashboard with KPI cards and charts.
- Run log and automated tests for key cleaning rules.

## Workflow
1. **Load** the source CSV and validate required columns.
2. **Profile** missing values, duplicate rows, invalid numeric values, and inconsistent categories.
3. **Clean** whitespace/casing, parse dates, remove duplicate order IDs, impute missing categorical/numeric values using documented rules, and correct invalid values.
4. **Enrich** with gross and net sales calculations.
5. **Report** cleaned data, quality metrics, grouped summaries, Excel workbook, HTML dashboard, and execution log.

## Data-cleaning rules
| Field / issue | Rule |
|---|---|
| Duplicate order IDs | Keep the first occurrence |
| Text categories | Trim whitespace and apply consistent title case |
| Missing region/channel/product/payment | Fill with `Unknown` |
| Missing quantity | Median of valid positive quantities, rounded to integer |
| Missing unit price | Median of valid positive unit prices |
| Quantity <= 0 | Replace with median of valid positive quantities |
| Unit price <= 0 | Replace with median of valid positive prices |
| Discount outside 0–1 | Set to 0 |
| Missing / invalid date | Fill with median valid order date |
| Email missing | Keep as `Unknown`; email is not required for sales aggregation |
| Sales calculations | Recompute gross and net sales from cleaned inputs |

The rules are explicit and deterministic so the workflow can be rerun consistently. In a production setting, imputation thresholds and business rules should be approved by the data owner.

## Repository structure
```text
├── data/
│   ├── raw/sales_orders_raw.csv
│   └── processed/sales_orders_cleaned.csv
├── reports/
│   ├── data_quality_report.json
│   ├── automated_sales_report.xlsx
│   ├── automated_dashboard.html
│   └── cleaning_summary.png
├── src/
│   └── pipeline.py
├── tests/
│   └── test_pipeline.py
├── logs/
│   └── pipeline.log
├── docs/
│   └── DATA_DICTIONARY.md
├── requirements.txt
└── README.md
```

## Quick start
**Requirements:** Python 3.10+

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the pipeline
python src/pipeline.py

# 4. Open reports/automated_dashboard.html in a browser
```

The script reads `data/raw/sales_orders_raw.csv` and regenerates the processed CSV, quality JSON, Excel workbook, dashboard, chart, and log.

## Report contents
- **Excel workbook:** Executive Summary, Data Quality, Region Summary, Channel Summary, Product Summary, and Cleaned Data sheets.
- **HTML dashboard:** KPI overview and sales breakdowns. It works locally without a web server.
- **JSON quality report:** Before/after row counts, duplicates, missing-value counts, invalid-value counts, and cleaning actions.

## Validation
Run the included tests:
```bash
python -m unittest discover -s tests -v
```

## Key metrics
The pipeline calculates metrics from the actual included input file each time it runs. No fixed results are hard-coded into this README.

## Limitations and responsible use
- Synthetic sample data only; results are for demonstration, not business decisions.
- Median imputation is a baseline approach and may not be suitable for every business process.
- `Unknown` preserves missing categorical information rather than guessing a category.
- The HTML dashboard is a lightweight reporting artifact, not a hosted BI service.
- Excel output is generated programmatically; no manual Excel steps are required.

## Author / submission
**Project:** Thiranex Internship — Task 04  
**Topic:** Data Cleaning & Reporting Automation

To submit, upload this complete project folder (or ZIP) to a public GitHub repository and paste the repository URL into the internship submission portal.
