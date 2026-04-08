# Databricks notebook source
# MAGIC %md
# MAGIC # Notebook 01: Download Kaggle Dataset to S3
# MAGIC **Purpose:** Download Online Retail II dataset from Kaggle API directly to S3.
# MAGIC Cloud-native — data never touches local disk.
# MAGIC
# MAGIC **Dataset:** mashlyn/online-retail-ii-uci
# MAGIC **Size:** ~1.06M rows, 2 CSV files
# MAGIC **Target:** s3://titan-2a-raw-data-dev/kaggle/

# COMMAND ----------
# MAGIC %md ## Step 1: Read credentials from secret scope

# COMMAND ----------
username = dbutils.secrets.get(scope="titan-2a-secrets", key="kaggle-username")
api_key  = dbutils.secrets.get(scope="titan-2a-secrets", key="kaggle-key")
print("Credentials loaded (values are masked by Databricks)")

# COMMAND ----------
# MAGIC %md ## Step 2: Install Kaggle library

# COMMAND ----------
# MAGIC %pip install kaggle
dbutils.library.restartPython()

# COMMAND ----------
# MAGIC %md ## Step 3: Configure Kaggle authentication

# COMMAND ----------
import os
# Re-read secrets after restartPython (kernel restarted above)
username = dbutils.secrets.get(scope="titan-2a-secrets", key="kaggle-username")
api_key  = dbutils.secrets.get(scope="titan-2a-secrets", key="kaggle-key")

os.environ["KAGGLE_USERNAME"] = username
os.environ["KAGGLE_KEY"]      = api_key
print("Kaggle auth configured")

# COMMAND ----------
# MAGIC %md ## Step 4: Download dataset to local /tmp

# COMMAND ----------
import kaggle
kaggle.api.authenticate()

download_path = "/tmp/retail"
os.makedirs(download_path, exist_ok=True)

kaggle.api.dataset_download_files(
    "mashlyn/online-retail-ii-uci",
    path=download_path,
    unzip=True
)

# List downloaded files
files = os.listdir(download_path)
print(f"Downloaded {len(files)} file(s): {files}")

# COMMAND ----------
# MAGIC %md ## Step 5: Upload from /tmp to S3

# COMMAND ----------
s3_target = "s3://titan-2a-raw-data-dev/kaggle/"

for f in files:
    src  = f"file:/tmp/retail/{f}"
    dest = f"{s3_target}{f}"
    dbutils.fs.cp(src, dest)
    print(f"Copied: {f} → {dest}")

# COMMAND ----------
# MAGIC %md ## Step 6: Verify files landed in S3

# COMMAND ----------
print("Files in S3:")
display(dbutils.fs.ls(s3_target))

# COMMAND ----------
# MAGIC %md ## Step 7: Quick row count check

# COMMAND ----------
df = spark.read.option("header", "true").csv(s3_target)
row_count = df.count()
print(f"Total rows across all CSV files: {row_count:,}")
print(f"Expected: ~1,067,371")
assert row_count > 1_000_000, f"Row count {row_count} is too low — check download"
print("Row count assertion passed")

# COMMAND ----------
# MAGIC %md ## Done
# MAGIC Dataset is in S3. Ready for Auto Loader Bronze ingestion.
# MAGIC Next notebook: 02_autoloader_bronze.py
