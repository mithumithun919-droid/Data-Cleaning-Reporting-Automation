# Run Guide

1. Install Python 3.10 or newer.
2. Run `pip install -r requirements.txt`.
3. Run `python src/pipeline.py` from the project root.
4. Review:
   - `data/processed/sales_orders_cleaned.csv`
   - `reports/data_quality_report.json`
   - `reports/automated_sales_report.xlsx`
   - `reports/automated_dashboard.html`
5. Run validation with `python -m unittest discover -s tests -v`.

The pipeline is deterministic for the included input data except for the generated timestamp in the JSON report and log.
