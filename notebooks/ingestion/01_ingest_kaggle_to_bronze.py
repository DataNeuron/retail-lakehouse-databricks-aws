# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Ingest Kaggle Data to Bronze
# MAGIC Downloads Online Retail II dataset from Kaggle API and loads to Bronze Delta table via Auto Loader.
# MAGIC - Source: Kaggle API (mashlyn/online-retail-ii-uci)
# MAGIC - Landing: Unity Catalog Volume (retail_sales.bronze.raw_files)
# MAGIC - Target: retail_sales.bronze.raw_transactions

# COMMAND ----------
# MAGIC %md ## Step 1: Download Kaggle dataset to Unity Catalog Volume

# COMMAND ----------
import os
import requests
import zipfile
import io

username = dbutils.secrets.get(scope="titan-2a-secrets", key="kaggle-username")
api_key  = dbutils.secrets.get(scope="titan-2a-secrets", key="kaggle-key")

# Create Volume if not exists
spark.sql("""
    CREATE VOLUME IF NOT EXISTS retail_sales.bronze.raw_files
    COMMENT 'Raw Kaggle CSV files landing zone'
""")
print("Volume ready: /Volumes/retail_sales/bronze/raw_files/")

# COMMAND ----------
# Download via Kaggle REST API (no library install needed)
url = "https://www.kaggle.com/api/v1/datasets/download/mashlyn/online-retail-ii-uci"
print("Downloading from Kaggle...")

r = requests.get(url, auth=(username, api_key), stream=True)
print(f"Status: {r.status_code}")

# Extract CSV from zip in memory
z = zipfile.ZipFile(io.BytesIO(r.content))
print(f"Files in zip: {z.namelist()}")
csv_content = z.read("online_retail_II.csv")
print(f"CSV size: {len(csv_content)/1024/1024:.1f} MB")

# COMMAND ----------
# Upload to Volume via Databricks Files REST API
token = dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiToken().get()
host  = dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiUrl().get()

upload_url = f"{host}/api/2.0/fs/files/Volumes/retail_sales/bronze/raw_files/online_retail_II.csv"
resp = requests.put(
    upload_url,
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/octet-stream"},
    data=csv_content
)
print(f"Upload status: {resp.status_code}")
assert resp.status_code == 204, f"Upload failed: {resp.text}"
print("File uploaded to Volume successfully")

# COMMAND ----------
# Verify file in Volume
display(dbutils.fs.ls("/Volumes/retail_sales/bronze/raw_files/"))

# COMMAND ----------
# MAGIC %md ## Step 2: Auto Loader - Load CSV to Bronze Delta Table

# COMMAND ----------
from pyspark.sql.functions import current_timestamp, to_date, col

bronze_source = "/Volumes/retail_sales/bronze/raw_files/"
bronze_target = "retail_sales.bronze.raw_transactions"
checkpoint    = "/Volumes/retail_sales/bronze/raw_files/_checkpoints/bronze/"

# Clear checkpoint if re-running
dbutils.fs.rm(checkpoint, recurse=True)

df = (spark.readStream
    .format("cloudFiles")
    .option("cloudFiles.format", "csv")
    .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
    .option("cloudFiles.schemaLocation", checkpoint + "schema")
    .option("header", "true")
    .option("encoding", "iso-8859-1")
    .load(bronze_source)
)

df = (df
    .withColumnRenamed("Customer ID", "customer_id")
    .withColumn("_ingestion_timestamp", current_timestamp())
    .withColumn("_source_file", col("_metadata.file_path"))
    .withColumn("_ingestion_date", to_date(current_timestamp()))
)

(df.writeStream
    .format("delta")
    .option("checkpointLocation", checkpoint)
    .option("mergeSchema", "true")
    .trigger(availableNow=True)
    .toTable(bronze_target)
)

print("Auto Loader complete")

# COMMAND ----------
# MAGIC %md ## Step 3: Verify Bronze Table

# COMMAND ----------
spark.sql("""
    SELECT
        COUNT(*) as total_rows,
        COUNT(DISTINCT Invoice) as unique_invoices,
        COUNT(DISTINCT customer_id) as unique_customers,
        COUNT(CASE WHEN customer_id IS NULL THEN 1 END) as null_customers,
        COUNT(CASE WHEN CAST(Quantity AS INT) < 0 THEN 1 END) as returns,
        COUNT(_rescued_data) as rescued_rows
    FROM retail_sales.bronze.raw_transactions
""").show()

print("Bronze ingestion complete and verified")
print("Next: Run 01_dlt_silver pipeline")
