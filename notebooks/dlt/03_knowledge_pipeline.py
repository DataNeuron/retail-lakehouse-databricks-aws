# Databricks notebook source
# MAGIC %md
# MAGIC # Knowledge Pipeline — Phase 1 Structure Setup
# MAGIC Creates product knowledge chunks table for Phase 3 Agentic RAG.
# MAGIC Phase 1: structure only. Phase 3: Vector Search index activated.

# COMMAND ----------
import dlt
from pyspark.sql.functions import col, concat_ws, lit, length

# COMMAND ----------
@dlt.table(
    name="retail_product.gold.product_knowledge_chunks",
    comment="Product description chunks for RAG — Vector Search activated in Phase 3"
)
def product_knowledge_chunks():
    return (
        dlt.read("retail_product.gold.dim_product")
        .filter(length(col("description")) > 10)
        .select(
            col("stock_code"),
            col("category"),
            col("description").alias("chunk_text"),
            concat_ws(" | ",
                col("category"),
                col("description")
            ).alias("full_context"),
            lit(500).alias("max_chunk_tokens"),
            lit("phase1_structure").alias("embedding_status")
        )
    )
