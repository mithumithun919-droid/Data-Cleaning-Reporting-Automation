import sys, unittest
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pipeline import clean_data

class CleaningTests(unittest.TestCase):
    def sample(self):
        return pd.DataFrame([
            {"order_id":"A1","order_date":"2025-01-01","customer_id":"C1","region":" south ",
             "sales_channel":"ONLINE ","product":"phone","quantity":2,"unit_price":100,
             "discount_pct":0.1,"payment_method":"upi","customer_email":"a@example.com"},
            {"order_id":"A1","order_date":"2025-01-01","customer_id":"C1","region":"South",
             "sales_channel":"Online","product":"Phone","quantity":2,"unit_price":100,
             "discount_pct":0.1,"payment_method":"Upi","customer_email":"a@example.com"},
            {"order_id":"A2","order_date":None,"customer_id":None,"region":None,
             "sales_channel":"Retail","product":"Tablet","quantity":-1,"unit_price":-5,
             "discount_pct":2,"payment_method":None,"customer_email":None}
        ])
    def test_deduplicates_and_fixes_invalids(self):
        cleaned, q = clean_data(self.sample())
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(q["duplicate_order_ids_removed"], 1)
        self.assertTrue((cleaned.quantity > 0).all())
        self.assertTrue((cleaned.unit_price > 0).all())
        self.assertTrue(cleaned.discount_pct.between(0,1).all())
        self.assertEqual(cleaned.isna().sum().sum(), 0)
    def test_sales_are_recomputed(self):
        cleaned, _ = clean_data(self.sample())
        row = cleaned.loc[cleaned.order_id=="A1"].iloc[0]
        self.assertAlmostEqual(row.gross_sales, 200)
        self.assertAlmostEqual(row.net_sales, 180)
if __name__ == "__main__":
    unittest.main()
