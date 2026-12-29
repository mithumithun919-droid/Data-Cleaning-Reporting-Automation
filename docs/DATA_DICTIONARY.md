# Data Dictionary

| Column | Description |
|---|---|
| order_id | Unique order identifier; used as the de-duplication key |
| order_date | Order date in ISO `YYYY-MM-DD` format |
| customer_id | Synthetic customer identifier |
| region | Sales region |
| sales_channel | Online, Retail, Wholesale, or Unknown |
| product | Product category |
| quantity | Positive units in the order |
| unit_price | Positive unit price, INR |
| discount_pct | Discount fraction between 0 and 1 |
| payment_method | Payment category |
| customer_email | Synthetic example email; no real personal data |
| gross_sales | quantity × unit_price |
| net_sales | gross_sales × (1 − discount_pct) |
