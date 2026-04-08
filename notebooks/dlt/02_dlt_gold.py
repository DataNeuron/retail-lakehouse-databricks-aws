# Databricks notebook source
# MAGIC %md
# MAGIC # DLT Gold Pipeline — Star Schema
# MAGIC Builds the star schema from Silver clean_transactions.
# MAGIC Run only through a DLT pipeline — not directly.
# MAGIC Tables: fact_sales, dim_customer, dim_product, dim_time, dim_geography

# COMMAND ----------
import dlt
from pyspark.sql.functions import (
    col, sha2, date_format, year, month,
    dayofmonth, hour, dayofweek, when,
    min as spark_min, max as spark_max,
    broadcast, lit
)
from pyspark.sql.types import LongType

# COMMAND ----------
# MAGIC %md ## dim_time

# COMMAND ----------
@dlt.table(
    name="retail_sales.gold.dim_time",
    comment="Time dimension — unique date hierarchy from invoice dates",
    table_properties={
        "delta.autoOptimize.optimizeWrite": "true",
        "delta.autoOptimize.autoCompact": "true"
    }
)
def dim_time():
    from pyspark.sql.functions import (
        col, year, month, dayofmonth, hour,
        dayofweek, when, date_format, to_date
    )
    from pyspark.sql.types import LongType

    return (
        dlt.read("retail_sales.silver.clean_transactions")
        .filter(col("InvoiceDate").isNotNull())
        .select(
            col("InvoiceDate"),
            date_format(col("InvoiceDate"), "yyyyMMddHH").cast(LongType()).alias("time_key"),
            to_date(col("InvoiceDate")).alias("invoice_date"),
            year(col("InvoiceDate")).alias("year"),
            month(col("InvoiceDate")).alias("month"),
            dayofmonth(col("InvoiceDate")).alias("day"),
            hour(col("InvoiceDate")).alias("hour"),
            dayofweek(col("InvoiceDate")).alias("day_of_week"),
            when(dayofweek(col("InvoiceDate")).isin([1, 7]), True)
                .otherwise(False).alias("is_weekend")
        )
        .dropDuplicates(["time_key"])
    )

# COMMAND ----------
# MAGIC %md ## dim_geography

# COMMAND ----------
@dlt.table(
    name="retail_product.gold.dim_geography",
    comment="Geography dimension — country to region mapping",

    table_properties={
        "delta.autoOptimize.optimizeWrite": "true",
        "delta.autoOptimize.autoCompact": "true"
    }
)
def dim_geography():
    return (
        dlt.read("retail_sales.silver.clean_transactions")
        .filter(col("Country").isNotNull())
        .select(
            sha2(col("Country"), 256).cast(LongType()).alias("geo_key"),
            col("Country").alias("country"),
            when(col("Country").isin(
                "United Kingdom", "Germany", "France", "Spain",
                "Netherlands", "Belgium", "Switzerland", "Portugal",
                "Italy", "Sweden", "Denmark", "Finland", "Norway"
            ), "Europe")
            .when(col("Country").isin(
                "USA", "Canada", "Brazil", "Mexico"
            ), "Americas")
            .when(col("Country").isin(
                "Australia", "Japan", "Singapore", "Hong Kong",
                "Bahrain", "Saudi Arabia", "United Arab Emirates"
            ), "Asia Pacific")
            .otherwise("Other")
            .alias("region")
        )
        .distinct()
    )

# COMMAND ----------
# MAGIC %md ## dim_product

# COMMAND ----------
@dlt.table(
    name="retail_product.gold.dim_product",
    comment="Product dimension — stock code, description, category",

    table_properties={
        "delta.autoOptimize.optimizeWrite": "true",
        "delta.autoOptimize.autoCompact": "true"
    }
)
def dim_product():
    return (
        dlt.read("retail_sales.silver.clean_transactions")
        .filter(col("StockCode").isNotNull())
        .select(
            sha2(col("StockCode"), 256).cast(LongType()).alias("product_key"),
            col("StockCode").alias("stock_code"),
            col("Description").alias("description"),
            when(col("StockCode").rlike("^[0-9]+$"), "Physical Product")
            .when(col("StockCode").startswith("GIFT"), "Gift Card")
            .when(col("StockCode").startswith("POST"), "Postage")
            .otherwise("Other")
            .alias("category")
        )
        .distinct()
        .orderBy("stock_code")
    )

# COMMAND ----------
# MAGIC %md ## dim_customer (SCD Type 2)

# COMMAND ----------
@dlt.table(
    name="retail_customer.gold.dim_customer",
    comment="Customer dimension — SCD Type 2 tracking country changes",

    table_properties={
        "delta.autoOptimize.optimizeWrite": "true",
        "delta.autoOptimize.autoCompact": "true",
        "pipelines.autoOptimize.zOrderCols": "customer_id"
    }
)
def dim_customer():
    return (
        dlt.read("retail_sales.silver.clean_transactions")
        .filter(col("customer_id").isNotNull())
        .groupBy("customer_id", "Country")
        .agg(
            spark_min("InvoiceDate").alias("first_purchase_date"),
            spark_max("InvoiceDate").alias("last_purchase_date")
        )
        .select(
            sha2(col("customer_id"), 256).cast(LongType()).alias("customer_key"),
            col("customer_id"),
            col("Country").alias("country"),
            col("first_purchase_date"),
            col("last_purchase_date"),
            lit(True).alias("is_current"),
            col("first_purchase_date").alias("valid_from"),
            lit(None).cast("timestamp").alias("valid_to")
        )
    )

# COMMAND ----------
# MAGIC %md ## fact_sales

# COMMAND ----------
@dlt.table(
    name="retail_sales.gold.fact_sales",
    comment="Fact table — all sales transactions with surrogate keys",

    partition_cols=["invoice_month"],
    table_properties={
        "delta.autoOptimize.optimizeWrite": "true",
        "delta.autoOptimize.autoCompact": "true",
        "pipelines.autoOptimize.zOrderCols": "customer_key,invoice_month"
    }
)
def fact_sales():
    from pyspark.sql.functions import col, date_format, broadcast
    from pyspark.sql.types import LongType

    silver = dlt.read("retail_sales.silver.clean_transactions")
    dim_t  = broadcast(dlt.read("retail_sales.gold.dim_time"))
    dim_g  = broadcast(dlt.read("retail_product.gold.dim_geography"))

    silver_with_key = silver.withColumn(
        "time_key_join",
        date_format(col("InvoiceDate"), "yyyyMMddHH").cast(LongType())
    )

    return (
        silver_with_key
        .join(dim_t, silver_with_key.time_key_join == dim_t.time_key, "left")
        .join(dim_g, silver_with_key.Country == dim_g.country, "left")
        .select(
            silver_with_key.Invoice.alias("invoice"),
            silver_with_key.customer_key,
            silver_with_key.product_key,
            dim_t.time_key,
            dim_g.geo_key,
            silver_with_key.Quantity.alias("quantity"),
            silver_with_key.Price.alias("unit_price"),
            silver_with_key.total_amount,
            silver_with_key.is_return,
            silver_with_key.invoice_month
        )
    )
