data "aws_caller_identity" "current" {}

resource "aws_iam_role" "databricks_unity_catalog" {
  name = "${var.project}-unity-catalog-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        AWS = "arn:aws:iam::414351767826:root"
      }
      Action = "sts:AssumeRole"
      Condition = {
        StringEquals = {
          "sts:ExternalId" = "7474658083919371"
        }
      }
    }]
  })

  tags = {
    Project     = var.project
    Environment = var.environment
  }
}

resource "aws_iam_role_policy" "databricks_s3_access" {
  name = "${var.project}-s3-access-policy"
  role = aws_iam_role.databricks_unity_catalog.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket",
          "s3:GetBucketLocation"
        ]
        Resource = [
          "${aws_s3_bucket.raw_data.arn}",
          "${aws_s3_bucket.raw_data.arn}/*",
          "${aws_s3_bucket.iceberg.arn}",
          "${aws_s3_bucket.iceberg.arn}/*",
          "${aws_s3_bucket.mlflow.arn}",
          "${aws_s3_bucket.mlflow.arn}/*"
        ]
      },
      {
        Effect   = "Allow"
        Action   = ["sts:AssumeRole"]
        Resource = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:role/${var.project}-unity-catalog-role"
      }
    ]
  })
}

output "unity_catalog_role_arn" {
  value = aws_iam_role.databricks_unity_catalog.arn
}
