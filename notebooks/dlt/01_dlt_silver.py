# Databricks notebook source
# MAGIC %md
# MAGIC # DLT Silver Pipeline
# MAGIC Cleans, validates, and type-casts Bronze data.
# MAGIC Run this notebook only through a DLT pipeline — not directly.
# MAGIC - Source: retail_sales.bronze.raw_transactions
# MAGIC - Target: retail_sales.silver.clean_transactions
# MAGIC - Quarantine: retail_sales.bronze.quarantine_transactions

# COMMAND ----------
import dlt
from pyspark.sql.functions import (
    col, trim, upper, to_timestamp, when,
    current_timestamp, date_format, sha2
)
from pyspark.sql.types import IntegerType, DecimalType

# COMMAND ----------
# MAGIC %md ## Bronze source view

# COMMAND ----------
@dlt.view(
    name="raw_transactions_view",
    comment="Streaming view on Bronze raw_transactions"
)
def raw_transactions_view():
    return spark.readStream.table("retail_sales.bronze.raw_transactions")

# COMMAND ----------
# MAGIC %md ## Silver: clean_transactions

# COMMAND ----------
@dlt.expect_or_drop("valid_invoice",     "Invoice IS NOT NULL")
@dlt.expect_or_drop("valid_description", "length(trim(Description)) > 0")
@dlt.expect("positive_quantity",         "CAST(Quantity AS INT) != 0")
@dlt.expect("positive_price",            "CAST(Price AS DOUBLE) > 0")
@dlt.table(
    name="retail_sales.silver.clean_transactions",
    comment="Silver: deduplicated, type-cast, validated transactions",
    table_properties={
        "delta.autoOptimize.optimizeWrite": "true",
        "delta.autoOptimize.autoCompact":   "true"
    }
)
def clean_transactions():
    return (
        dlt.read_stream("raw_transactions_view")
        .withColumn("Quantity",    col("Quantity").cast(IntegerType()))
        .withColumn("Price",       col("Price").cast(DecimalType(10, 2)))
        .withColumn("InvoiceDate", to_timestamp(col("InvoiceDate")))
        .withColumn("is_return",   col("Quantity") < 0)
        .withColumn("total_amount", col("Quantity") * col("Price"))
        .withColumn("invoice_month", date_format(col("InvoiceDate"), "yyyy-MM"))
        .withColumn("Description", trim(col("Description")))
        .withColumn("Country",     trim(upper(col("Country"))))
        .withColumn("StockCode",   trim(col("StockCode")))
        .withColumn("customer_key", sha2(col("customer_id"), 256).cast("bigint"))
        .withColumn("product_key",  sha2(col("StockCode"), 256).cast("bigint"))
        .withColumn("geo_key",      sha2(col("Country"), 256).cast("bigint"))
        .dropDuplicates(["Invoice", "StockCode"])
        .drop("_rescued_data")
    )

# COMMAND ----------
# MAGIC %md ## Quarantine: dropped rows

# COMMAND ----------
@dlt.table(
    name="retail_sales.bronze.quarantine_transactions",
    comment="Rows dropped by Silver expectations — audit trail"
)
def quarantine_transactions():
    return (
        dlt.read_stream("raw_transactions_view")
        .filter(
            col("Invoice").isNull() |
            col("Description").isNull() |
            (trim(col("Description")) == "")
        )
        .withColumn("rejection_reason",
            when(col("Invoice").isNull(), "null_invoice")
            .when(
                col("Description").isNull() |
                (trim(col("Description")) == ""),
                "empty_description"
            )
            .otherwise("unknown")
        )
        .withColumn("rejection_timestamp", current_timestamp())
    )
