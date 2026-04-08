# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Verify DLT Pipeline Tables
# MAGIC Row counts across all medallion layers.

# COMMAND ----------
spark.sql("""
SELECT 'fact_sales' as table_name, COUNT(*) as rows
FROM retail_sales.silver.fact_sales
UNION ALL
SELECT 'dim_customer', COUNT(*)
FROM retail_sales.silver.dim_customer
UNION ALL
SELECT 'dim_product', COUNT(*)
FROM retail_sales.silver.dim_product
UNION ALL
SELECT 'dim_time', COUNT(*)
FROM retail_sales.silver.dim_time
UNION ALL
SELECT 'dim_geography', COUNT(*)
FROM retail_sales.silver.dim_geography
UNION ALL
SELECT 'product_knowledge_chunks', COUNT(*)
FROM retail_sales.silver.product_knowledge_chunks
UNION ALL
SELECT 'clean_transactions', COUNT(*)
FROM retail_sales.silver.clean_transactions
UNION ALL
SELECT 'quarantine_transactions', COUNT(*)
FROM retail_sales.silver.quarantine_transactions
ORDER BY table_name
""").show()
