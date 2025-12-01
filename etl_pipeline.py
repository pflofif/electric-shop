# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "psycopg2-binary",
#     "pandas",
#     "pyarrow",
#     "azure-storage-blob",
#     "python-dotenv"
# ]
# ///

import os
import time
import pandas as pd
import psycopg2
from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv

load_dotenv()

DB_CONNECTION = os.getenv("DB_CONNECTION")
AZURE_CONNECTION_STRING = os.getenv("AZURE_CONNECTION_STRING")
CONTAINER_NAME = os.getenv("AZURE_CONTAINER_RAW", "raw-data")

TABLES = [
    "customers", "suppliers", "addresses", "products", 
    "orders", "order_items", "payments", "shipments", "reviews"
]

LOCAL_CSV_DIR = "./export_csv"
LOCAL_PARQUET_DIR = "./export_parquet"

def ensure_dirs():
    os.makedirs(LOCAL_CSV_DIR, exist_ok=True)
    os.makedirs(LOCAL_PARQUET_DIR, exist_ok=True)

def run_pipeline():
    print("STARTING ETL PIPELINE...\n")
    
    try:
        conn = psycopg2.connect(DB_CONNECTION)
    except Exception as e:
        print(f"DB Connection Failed: {e}")
        return

    try:
        blob_service_client = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)
        container_client = blob_service_client.get_container_client(CONTAINER_NAME)
        if not container_client.exists():
            container_client.create_container()
            print(f"Created Azure Container: {CONTAINER_NAME}")
    except Exception as e:
        print(f"Azure Connection Failed: {e}")
        conn.close()
        return

    for table in TABLES:
        print(f"Processing table: '{table}'")
        
        print(f"   -> Querying Database...", end=" ")
        query = f"SELECT * FROM {table}"
        df = pd.read_sql(query, conn)
        
        csv_path = os.path.join(LOCAL_CSV_DIR, f"{table}.csv")
        df.to_csv(csv_path, index=False)
        print("Exported to CSV.")

        parquet_path = os.path.join(LOCAL_PARQUET_DIR, f"{table}.parquet")
        df.to_parquet(parquet_path, index=False, allow_truncated_timestamps=True, use_deprecated_int96_timestamps=True)
        print("Converted to Parquet.")
        blob_name = f"{table}.parquet"
        print(f"Uploading to Azure...", end=" ")
        
        with open(parquet_path, "rb") as data:
            container_client.upload_blob(name=blob_name, data=data, overwrite=True)
        print("Uploaded.")

    conn.close()
    print("\n PIPELINE FINISHED.")

if __name__ == "__main__":
    ensure_dirs()
    run_pipeline()