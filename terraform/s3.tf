# Raw data bucket — Kaggle CSV lands here
resource "aws_s3_bucket" "raw_data" {
  bucket = "${var.project}-raw-data-${var.environment}"
  tags = {
    Project     = var.project
    Environment = var.environment
    Purpose     = "raw-ingestion"
    Phase       = "phase1"
  }
}

resource "aws_s3_bucket_versioning" "raw_data" {
  bucket = aws_s3_bucket.raw_data.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "raw_data" {
  bucket = aws_s3_bucket.raw_data.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "raw_data" {
  bucket                  = aws_s3_bucket.raw_data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# UniForm / Iceberg metadata bucket
resource "aws_s3_bucket" "iceberg" {
  bucket = "${var.project}-iceberg-${var.environment}"
  tags = {
    Project     = var.project
    Environment = var.environment
    Purpose     = "iceberg-uniform"
    Phase       = "phase1"
  }
}

resource "aws_s3_bucket_versioning" "iceberg" {
  bucket = aws_s3_bucket.iceberg.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "iceberg" {
  bucket = aws_s3_bucket.iceberg.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "iceberg" {
  bucket                  = aws_s3_bucket.iceberg.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# MLflow artifacts bucket
resource "aws_s3_bucket" "mlflow" {
  bucket = "${var.project}-mlflow-${var.environment}"
  tags = {
    Project     = var.project
    Environment = var.environment
    Purpose     = "mlflow-artifacts"
    Phase       = "phase1"
  }
}

resource "aws_s3_bucket_versioning" "mlflow" {
  bucket = aws_s3_bucket.mlflow.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "mlflow" {
  bucket = aws_s3_bucket.mlflow.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "mlflow" {
  bucket                  = aws_s3_bucket.mlflow.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

output "raw_data_bucket"  { value = aws_s3_bucket.raw_data.bucket }
output "iceberg_bucket"   { value = aws_s3_bucket.iceberg.bucket }
output "mlflow_bucket"    { value = aws_s3_bucket.mlflow.bucket }
