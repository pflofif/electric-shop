# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "pandas",
#     "azure-storage-blob",
#     "python-dotenv"
# ]
# ///

import time
import pandas as pd
from azure.storage.blob import BlobServiceClient
import os
from dotenv import load_dotenv

load_dotenv()

AZURE_CONNECTION_STRING = os.getenv("AZURE_CONNECTION_STRING")
CONTAINER_NAME = os.getenv("AZURE_CONTAINER_STREAMING", "streaming-input")
SOURCE_FILE = "./export_csv/orders.csv"

def simulate_stream():
    print("Starting")
    
    blob_service = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)
    container = blob_service.get_container_client(CONTAINER_NAME)
    
    df = pd.read_csv(SOURCE_FILE)
    print(f"Loaded {len(df)} total orders. Splitting into batches.")

    chunk_size = 1000
    num_chunks = len(df) // chunk_size

    for i in range(num_chunks):
        batch = df.iloc[i*chunk_size : (i+1)*chunk_size]
        
        filename = f"orders_batch_{i}.csv"
        batch.to_csv(filename, index=False)
        
        print(f"   -> Uploading {filename}...", end=" ")
        with open(filename, "rb") as data:
            container.upload_blob(name=filename, data=data, overwrite=True)
        print("Sent")
        
        os.remove(filename)
        time.sleep(5)

if __name__ == "__main__":
    simulate_stream()