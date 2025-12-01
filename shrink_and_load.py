# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "psycopg2-binary",
#     "pandas",
#     "numpy",
#     "python-dotenv"
# ]
# ///

import pandas as pd
import psycopg2
import os
import shutil
import time
from dotenv import load_dotenv

load_dotenv()

CONNECTION_STRING = os.getenv("DB_CONNECTION")
SOURCE_FOLDER = "./ecom_csv_final"
TEMP_FOLDER = "./ecom_csv_final_temp" 

CUSTOMER_LIMIT = 40000 

def filter_and_save():
    if os.path.exists(TEMP_FOLDER):
        shutil.rmtree(TEMP_FOLDER)
    os.makedirs(TEMP_FOLDER)

    print(f"Shrinking dataset to {CUSTOMER_LIMIT} customers...")

    print("   Processing Customers...", end=" ")
    df_cust = pd.read_csv(f"{SOURCE_FOLDER}/customers.csv")
    df_cust = df_cust.head(CUSTOMER_LIMIT)
    df_cust.to_csv(f"{TEMP_FOLDER}/customers.csv", index=False)
    valid_customer_ids = set(df_cust['customer_id'].unique())
    print(f"Kept {len(df_cust)} rows.")

    print("   Processing Suppliers & Products (Keeping all)...", end=" ")
    shutil.copy(f"{SOURCE_FOLDER}/suppliers.csv", f"{TEMP_FOLDER}/suppliers.csv")
    shutil.copy(f"{SOURCE_FOLDER}/products.csv", f"{TEMP_FOLDER}/products.csv")
    print("Done.")

    print("   Processing Addresses...", end=" ")
    df_addr = pd.read_csv(f"{SOURCE_FOLDER}/addresses.csv")
    df_addr = df_addr[df_addr['customer_id'].isin(valid_customer_ids)]
    df_addr.to_csv(f"{TEMP_FOLDER}/addresses.csv", index=False)
    print(f"Kept {len(df_addr)} rows.")

    print("   Processing Orders...", end=" ")
    df_ord = pd.read_csv(f"{SOURCE_FOLDER}/orders.csv")
    df_ord = df_ord[df_ord['customer_id'].isin(valid_customer_ids)]
    df_ord.to_csv(f"{TEMP_FOLDER}/orders.csv", index=False)
    valid_order_ids = set(df_ord['order_id'].unique())
    print(f"Kept {len(df_ord)} rows.")

    for file in ["order_items.csv", "payments.csv", "shipments.csv"]:
        print(f"   Processing {file}...", end=" ")
        df = pd.read_csv(f"{SOURCE_FOLDER}/{file}")
        df = df[df['order_id'].isin(valid_order_ids)]
        df.to_csv(f"{TEMP_FOLDER}/{file}", index=False)
        print(f"Kept {len(df)} rows.")

    print("   Processing Reviews...", end=" ")
    df_rev = pd.read_csv(f"{SOURCE_FOLDER}/reviews.csv")
    df_rev = df_rev[df_rev['customer_id'].isin(valid_customer_ids)]
    df_rev.to_csv(f"{TEMP_FOLDER}/reviews.csv", index=False)
    print(f"Kept {len(df_rev)} rows.")

ddl_commands = """
DROP TABLE IF EXISTS reviews, shipments, payments, order_items, orders, products, addresses, suppliers, customers CASCADE;

CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY, first_name VARCHAR(100), last_name VARCHAR(100), email VARCHAR(150),
    phone_number VARCHAR(50), address TEXT, city VARCHAR(100), country VARCHAR(100), created_at TIMESTAMP
);

CREATE TABLE suppliers (
    supplier_id SERIAL PRIMARY KEY, supplier_name VARCHAR(150), contact_name VARCHAR(100),
    address TEXT, city VARCHAR(100), country VARCHAR(100), phone_number VARCHAR(50), email VARCHAR(150)
);

CREATE TABLE addresses (
    address_id SERIAL PRIMARY KEY, customer_id INT REFERENCES customers(customer_id),
    address TEXT, city VARCHAR(100), country VARCHAR(100), postal_code VARCHAR(20)
);

CREATE TABLE products (
    product_id SERIAL PRIMARY KEY, product_name VARCHAR(200), category VARCHAR(100), subcategory VARCHAR(100),
    price NUMERIC(10, 2), supplier_id INT REFERENCES suppliers(supplier_id), available_from TIMESTAMP
);

CREATE TABLE orders (
    order_id SERIAL PRIMARY KEY, order_date TIMESTAMP, customer_id INT REFERENCES customers(customer_id),
    total_price NUMERIC(10, 2), order_status VARCHAR(50), shipping_address_id INT REFERENCES addresses(address_id),
    billing_address TEXT, created_at TIMESTAMP
);

CREATE TABLE order_items (
    order_item_id SERIAL PRIMARY KEY, order_id INT REFERENCES orders(order_id), product_id INT REFERENCES products(product_id),
    quantity INT, price_at_purchase NUMERIC(10, 2), line_total NUMERIC(10, 2)
);

CREATE TABLE payments (
    payment_id SERIAL PRIMARY KEY, order_id INT REFERENCES orders(order_id), payment_method VARCHAR(50),
    payment_date TIMESTAMP, amount NUMERIC(10, 2), transaction_status VARCHAR(50), provider_transaction_id VARCHAR(100)
);

CREATE TABLE shipments (
    shipment_id SERIAL PRIMARY KEY, order_id INT REFERENCES orders(order_id), shipment_date TIMESTAMP,
    carrier VARCHAR(100), tracking_number VARCHAR(100), delivery_date TIMESTAMP, shipment_status VARCHAR(50), shipping_cost NUMERIC(10, 2)
);

CREATE TABLE reviews (
    review_id SERIAL PRIMARY KEY, product_id INT REFERENCES products(product_id), customer_id INT REFERENCES customers(customer_id),
    rating INT, review_text TEXT, review_date TIMESTAMP, verified_purchase BOOLEAN
);
"""

files_to_load = ["customers.csv", "suppliers.csv", "addresses.csv", "products.csv", "orders.csv", "order_items.csv", "payments.csv", "shipments.csv", "reviews.csv"]

def load_to_db():
    conn = None
    try:
        print("\n Connecting to Neon DB")
        conn = psycopg2.connect(CONNECTION_STRING)
        cur = conn.cursor()

        print(" Re-creating Schema")
        cur.execute(ddl_commands)
        conn.commit()

        print("Uploading Shrinked Data")
        for filename in files_to_load:
            file_path = os.path.join(TEMP_FOLDER, filename)
            table_name = filename.replace('.csv', '')
            
            print(f"Loading {table_name}", end=" ", flush=True)
            with open(file_path, 'r', encoding='utf-8') as f:
                sql = f"COPY {table_name} FROM STDIN WITH CSV HEADER"
                cur.copy_expert(sql, f)
            conn.commit()
            print("Done.")

        print("\n SUCCESS! Mini-DWH is ready")

    except Exception as e:
        print(f"\n Error: {e}")
    finally:
        if conn: conn.close()

if __name__ == "__main__":
    filter_and_save()
    load_to_db()