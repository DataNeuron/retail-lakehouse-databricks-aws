resource "databricks_storage_credential" "titan_s3" {
  name = "${var.project}-s3-credential"
  aws_iam_role {
    role_arn = aws_iam_role.databricks_unity_catalog.arn
  }
  comment = "S3 storage credential for Titan 2A — links Unity Catalog to AWS IAM role"
}

resource "databricks_external_location" "raw_data" {
  name            = "${var.project}-raw-data"
  url             = "s3://${aws_s3_bucket.raw_data.bucket}"
  credential_name = databricks_storage_credential.titan_s3.name
  comment         = "Raw Kaggle data landing zone — Auto Loader reads from here"
}

resource "databricks_external_location" "iceberg" {
  name            = "${var.project}-iceberg"
  url             = "s3://${aws_s3_bucket.iceberg.bucket}"
  credential_name = databricks_storage_credential.titan_s3.name
  comment         = "UniForm Iceberg metadata — Athena reads Delta tables via this"
}

resource "databricks_external_location" "mlflow" {
  name            = "${var.project}-mlflow"
  url             = "s3://${aws_s3_bucket.mlflow.bucket}"
  credential_name = databricks_storage_credential.titan_s3.name
  comment         = "MLflow artifacts storage"
}

resource "databricks_catalog" "retail_sales" {
  name         = "retail_sales"
  comment      = "Sales domain — fact_sales, dim_time, revenue metrics, serving tables"
  storage_root = "s3://${aws_s3_bucket.iceberg.bucket}/retail_sales"
  properties = {
    domain  = "sales"
    project = "titan-2a"
    phase   = "phase1"
  }
  depends_on = [databricks_external_location.iceberg]
}

resource "databricks_catalog" "retail_customer" {
  name         = "retail_customer"
  comment      = "Customer domain — dim_customer SCD Type 2, segmentation, RFM scores"
  storage_root = "s3://${aws_s3_bucket.iceberg.bucket}/retail_customer"
  properties = {
    domain  = "customer"
    project = "titan-2a"
    phase   = "phase1"
  }
  depends_on = [databricks_external_location.iceberg]
}

resource "databricks_catalog" "retail_product" {
  name         = "retail_product"
  comment      = "Product domain — dim_product, dim_geography, stock metrics, demand forecast"
  storage_root = "s3://${aws_s3_bucket.iceberg.bucket}/retail_product"
  properties = {
    domain  = "product"
    project = "titan-2a"
    phase   = "phase1"
  }
  depends_on = [databricks_external_location.iceberg]
}

locals {
  domain_schemas = {
    "retail_sales" = {
      catalog = databricks_catalog.retail_sales.name
      schemas = ["bronze", "silver", "gold", "serving"]
    }
    "retail_customer" = {
      catalog = databricks_catalog.retail_customer.name
      schemas = ["bronze", "silver", "gold", "serving"]
    }
    "retail_product" = {
      catalog = databricks_catalog.retail_product.name
      schemas = ["bronze", "silver", "gold", "serving"]
    }
  }
}

resource "databricks_schema" "domain_schemas" {
  for_each = {
    for item in flatten([
      for domain, config in local.domain_schemas : [
        for schema in config.schemas : {
          key     = "${domain}.${schema}"
          catalog = config.catalog
          schema  = schema
          domain  = domain
        }
      ]
    ]) : item.key => item
  }

  catalog_name = each.value.catalog
  name         = each.value.schema
  comment      = "${each.value.schema} layer — ${each.value.domain} domain"

  properties = {
    layer   = each.value.schema
    domain  = each.value.domain
    project = "titan-2a"
  }

  depends_on = [
    databricks_catalog.retail_sales,
    databricks_catalog.retail_customer,
    databricks_catalog.retail_product
  ]
}

# Using existing Starter Warehouse — free tier only allows one warehouse
# and it cannot be deleted, so we reference it as a data source
data "databricks_sql_warehouse" "titan_warehouse" {
  name = "Serverless Starter Warehouse"
}

resource "databricks_cluster_policy" "titan_dev" {
  name = "${var.project}-dev-policy"
  definition = jsonencode({
    "spark_version" : {
      "type" : "allowlist",
      "values" : ["15.4.x-scala2.12", "14.3.x-scala2.12"]
    },
    "node_type_id" : {
      "type" : "allowlist",
      "values" : ["i3.xlarge", "m5d.large", "r5d.large"]
    },
    "num_workers" : {
      "type" : "range",
      "minValue" : 0,
      "maxValue" : 2,
      "defaultValue" : 0
    },
    "autotermination_minutes" : {
      "type" : "fixed",
      "value" : 20,
      "hidden" : false
    },
    "data_security_mode" : {
      "type" : "fixed",
      "value" : "SINGLE_USER"
    },
    "spark_conf.spark.databricks.delta.preview.enabled" : {
      "type" : "fixed",
      "value" : "true"
    }
  })
}

output "warehouse_id" {
  value       = data.databricks_sql_warehouse.titan_warehouse.id
  description = "SQL Warehouse ID — use this to run queries against Gold tables"
}

output "catalog_names" {
  value = {
    sales    = databricks_catalog.retail_sales.name
    customer = databricks_catalog.retail_customer.name
    product  = databricks_catalog.retail_product.name
  }
  description = "Unity Catalog domain catalog names"
}
