import pandas as pd
import sqlite3
import os

db_path = "sales_warehouse.db"
data_dir = "data"

files = {
    "fact_sales": "fact_sales.csv",
    "dim_customers": "dim_customers.csv",
    "dim_products": "dim_products.csv"
}

conn = sqlite3.connect(db_path)

for table_name, filename in files.items():
    file_path = os.path.join(data_dir, filename)
    df = pd.read_csv(file_path)
    df.columns = [col.strip().lower() for col in df.columns]
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    print(f"Loaded {len(df)} rows into table '{table_name}'")

conn.close()
print("Done! Created sales_warehouse.db successfully.")