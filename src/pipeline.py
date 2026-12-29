from pathlib import Path
import json, logging
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/sales_orders_raw.csv"
OUT = ROOT / "data/processed/sales_orders_cleaned.csv"
REPORTS = ROOT / "reports"
LOGS = ROOT / "logs"
REQUIRED = ["order_id","order_date","customer_id","region","sales_channel","product",
            "quantity","unit_price","discount_pct","payment_method","customer_email"]

def setup_logging():
    LOGS.mkdir(exist_ok=True)
    logging.basicConfig(filename=LOGS/"pipeline.log", level=logging.INFO,
                        format="%(asctime)s | %(levelname)s | %(message)s", force=True)

def clean_data(raw: pd.DataFrame):
    missing_cols = sorted(set(REQUIRED)-set(raw.columns))
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    df = raw[REQUIRED].copy()
    before_rows = len(df)
    missing_before = df.isna().sum().astype(int).to_dict()
    duplicate_rows = int(df.duplicated(subset=["order_id"]).sum())
    invalid = {
        "quantity_nonpositive": int((pd.to_numeric(df.quantity, errors="coerce") <= 0).sum()),
        "unit_price_nonpositive": int((pd.to_numeric(df.unit_price, errors="coerce") <= 0).sum()),
        "discount_out_of_range": int(((pd.to_numeric(df.discount_pct, errors="coerce") < 0) |
                                      (pd.to_numeric(df.discount_pct, errors="coerce") > 1)).sum())
    }
    # Normalize text values.
    for c in ["order_id","customer_id","region","sales_channel","product","payment_method","customer_email"]:
        df[c] = df[c].astype("string").str.strip()
        df[c] = df[c].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    for c in ["region","sales_channel","product","payment_method"]:
        df[c] = df[c].str.title()
    # De-duplicate by business key.
    df = df.drop_duplicates(subset=["order_id"], keep="first").copy()
    # Parse and impute dates.
    df["order_date"] = pd.to_datetime(df.order_date, errors="coerce")
    valid_dates = df.order_date.dropna()
    date_fill = valid_dates.sort_values().iloc[len(valid_dates)//2] if len(valid_dates) else pd.Timestamp("2025-01-01")
    df["order_date"] = df.order_date.fillna(date_fill)
    # Numeric conversion and deterministic business-rule cleaning.
    for c in ["quantity","unit_price","discount_pct"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    valid_qty = df.loc[df.quantity > 0, "quantity"]
    qty_fill = max(1, int(round(valid_qty.median()))) if len(valid_qty) else 1
    valid_price = df.loc[df.unit_price > 0, "unit_price"]
    price_fill = float(valid_price.median()) if len(valid_price) else 1.0
    df.loc[df.quantity <= 0, "quantity"] = np.nan
    df["quantity"] = df.quantity.fillna(qty_fill).round().astype(int)
    df.loc[df.unit_price <= 0, "unit_price"] = np.nan
    df["unit_price"] = df.unit_price.fillna(price_fill).round(2)
    df.loc[~df.discount_pct.between(0,1), "discount_pct"] = 0
    df["discount_pct"] = df.discount_pct.fillna(0).round(3)
    for c in ["region","sales_channel","product","payment_method"]:
        df[c] = df[c].fillna("Unknown")
    for c in ["customer_id","customer_email"]:
        df[c] = df[c].fillna("Unknown")
    df["gross_sales"] = (df.quantity * df.unit_price).round(2)
    df["net_sales"] = (df.gross_sales * (1-df.discount_pct)).round(2)
    df["order_date"] = df.order_date.dt.strftime("%Y-%m-%d")
    df = df.sort_values(["order_date","order_id"]).reset_index(drop=True)
    quality = {
        "source_file": str(RAW.relative_to(ROOT)),
        "rows_before": before_rows, "rows_after": int(len(df)),
        "duplicate_order_ids_removed": duplicate_rows,
        "missing_values_before": missing_before,
        "invalid_values_detected": invalid,
        "missing_values_after": df.isna().sum().astype(int).to_dict(),
        "cleaning_actions": [
            "Trimmed whitespace and standardized category capitalization",
            "Removed duplicate order IDs, keeping the first occurrence",
            f"Imputed missing/invalid quantity with valid median ({qty_fill})",
            f"Imputed missing/invalid unit price with valid median ({price_fill:.2f})",
            "Set missing discounts to 0 and out-of-range discounts to 0",
            f"Filled missing/invalid order dates with median valid date ({date_fill.date()})",
            "Filled missing categorical identifiers with Unknown",
            "Recomputed gross_sales and net_sales from cleaned inputs"
        ],
        "cleaned_at_utc": pd.Timestamp.utcnow().isoformat()
    }
    return df, quality

def make_reports(df, quality):
    REPORTS.mkdir(exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    (REPORTS/"data_quality_report.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")
    region = df.groupby("region", as_index=False).agg(orders=("order_id","count"), net_sales=("net_sales","sum"), avg_order_value=("net_sales","mean"))
    channel = df.groupby("sales_channel", as_index=False).agg(orders=("order_id","count"), net_sales=("net_sales","sum"))
    product = df.groupby("product", as_index=False).agg(orders=("order_id","count"), units=("quantity","sum"), net_sales=("net_sales","sum"))
    kpis = pd.DataFrame({"Metric":["Clean orders","Net sales","Average order value","Units sold","Unique customers"],
                         "Value":[len(df), round(df.net_sales.sum(),2), round(df.net_sales.mean(),2), int(df.quantity.sum()), int(df.customer_id.nunique())]})
    xlsx = REPORTS/"automated_sales_report.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as writer:
        kpis.to_excel(writer, sheet_name="Executive Summary", index=False)
        pd.DataFrame([{"Metric":"Rows before cleaning","Value":quality["rows_before"]},
                      {"Metric":"Rows after cleaning","Value":quality["rows_after"]},
                      {"Metric":"Duplicate order IDs removed","Value":quality["duplicate_order_ids_removed"]},
                      {"Metric":"Missing cells after cleaning","Value":int(df.isna().sum().sum())}]).to_excel(writer, sheet_name="Data Quality", index=False)
        region.to_excel(writer, sheet_name="Region Summary", index=False)
        channel.to_excel(writer, sheet_name="Channel Summary", index=False)
        product.to_excel(writer, sheet_name="Product Summary", index=False)
        df.to_excel(writer, sheet_name="Cleaned Data", index=False)
        for ws in writer.book.worksheets:
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="17365D")
                cell.alignment = Alignment(horizontal="center")
            for col in ws.columns:
                width = min(max(max(len(str(c.value or "")) for c in col)+2, 12), 32)
                ws.column_dimensions[get_column_letter(col[0].column)].width = width
    # Static chart
    fig, ax = plt.subplots(figsize=(9,5))
    region.sort_values("net_sales", ascending=False).plot(kind="bar", x="region", y="net_sales", ax=ax, legend=False)
    ax.set_title("Net Sales by Region"); ax.set_xlabel("Region"); ax.set_ylabel("Net sales")
    ax.tick_params(axis="x", rotation=0); fig.tight_layout()
    fig.savefig(REPORTS/"cleaning_summary.png", dpi=160); plt.close(fig)
    # Self-contained offline HTML dashboard.
    payload = {"kpis":{"orders":int(len(df)),"net_sales":round(float(df.net_sales.sum()),2),
                       "avg_order":round(float(df.net_sales.mean()),2),"units":int(df.quantity.sum()),
                       "customers":int(df.customer_id.nunique())},
               "region":region.to_dict(orient="records"),
               "channel":channel.to_dict(orient="records"),
               "product":product.to_dict(orient="records"),
               "quality":{"before":quality["rows_before"],"after":quality["rows_after"],
                          "duplicates":quality["duplicate_order_ids_removed"]}}
    html = """<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>Automated Sales & Data Quality Report</title><style>
body{font-family:Arial,sans-serif;background:#f3f6fb;color:#17233b;margin:0;padding:28px}
h1{margin-bottom:4px}.sub{color:#64748b;margin-top:0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}
.card{background:white;padding:20px;border-radius:14px;box-shadow:0 3px 14px #17233b12}.label{color:#64748b;font-size:13px}.value{font-size:25px;font-weight:700;margin-top:8px}
section{background:white;margin-top:18px;padding:20px;border-radius:14px}.bar{height:13px;background:#e8eef8;border-radius:8px;overflow:hidden;margin:7px 0 13px}.fill{height:100%;background:#2864dc}
table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:9px;border-bottom:1px solid #e8eef8}
small{color:#64748b}@media(max-width:600px){body{padding:14px}}
</style></head><body><h1>Data Cleaning & Reporting Automation</h1><p class='sub'>Thiranex Internship · Task 04 · Synthetic sales dataset</p>
<div class='grid' id='kpis'></div><section><h2>Data quality</h2><div id='quality'></div></section>
<section><h2>Net sales by region</h2><div id='regions'></div></section><section><h2>Channel summary</h2><div id='channels'></div></section>
<section><h2>Product summary</h2><div id='products'></div></section><p><small>Generated automatically from the cleaned CSV. Currency values are in INR (₹); dataset is synthetic.</small></p>
<script>const d=PAYLOAD;const fmt=n=>'₹'+Number(n).toLocaleString('en-IN',{maximumFractionDigits:0});
const cards=[['Clean orders',d.kpis.orders.toLocaleString()],['Net sales',fmt(d.kpis.net_sales)],['Average order value',fmt(d.kpis.avg_order)],['Units sold',d.kpis.units.toLocaleString()],['Unique customers',d.kpis.customers.toLocaleString()]];
document.getElementById('kpis').innerHTML=cards.map(x=>`<div class="card"><div class="label">${x[0]}</div><div class="value">${x[1]}</div></div>`).join('');
document.getElementById('quality').innerHTML=`<p>Rows before: <b>${d.quality.before}</b> · Rows after: <b>${d.quality.after}</b> · Duplicate order IDs removed: <b>${d.quality.duplicates}</b></p>`;
function bars(id,rows,label){let max=Math.max(...rows.map(x=>x.net_sales));document.getElementById(id).innerHTML=rows.map(x=>`<div><b>${x[label]}</b> — ${fmt(x.net_sales)}</div><div class="bar"><div class="fill" style="width:${100*x.net_sales/max}%"></div></div>`).join('')}
function table(id,rows){let keys=Object.keys(rows[0]||{});document.getElementById(id).innerHTML='<table><thead><tr>'+keys.map(k=>'<th>'+k.replaceAll('_',' ')+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+keys.map(k=>'<td>'+(typeof r[k]==='number'&&k.includes('sales')?fmt(r[k]):r[k])+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
bars('regions',d.region,'region');table('channels',d.channel);table('products',d.product);
</script></body></html>""".replace("PAYLOAD", json.dumps(payload))
    (REPORTS/"automated_dashboard.html").write_text(html, encoding="utf-8")

def run():
    setup_logging()
    logging.info("Starting data cleaning and reporting pipeline")
    raw = pd.read_csv(RAW)
    cleaned, quality = clean_data(raw)
    make_reports(cleaned, quality)
    logging.info("Completed successfully: %s raw rows -> %s cleaned rows", quality["rows_before"], quality["rows_after"])
    print(json.dumps({"rows_before":quality["rows_before"],"rows_after":quality["rows_after"],
                      "duplicates_removed":quality["duplicate_order_ids_removed"],
                      "net_sales":round(float(cleaned.net_sales.sum()),2)}, indent=2))

if __name__ == "__main__":
    run()
