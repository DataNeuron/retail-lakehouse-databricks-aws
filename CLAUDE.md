# Project Titan 2A — CLAUDE.md

## Project
AI-First Retail Lakehouse Platform on Databricks + AWS.
Dataset: Kaggle Online Retail II (1.06M rows, UK e-commerce 2009-2011).

## Workspace
- Databricks: https://adb-7474658083919371.11.azuredatabricks.net
- Workspace ID: 7474658083919371
- AWS Region: us-east-1
- Working dir: E:\AI Architect projects\project titan\Databricks\titan-2a

## Architecture
- Bronze to Silver to Gold medallion (DLT pipelines)
- Star schema: fact_sales, dim_customer (SCD2), dim_product, dim_time, dim_geography
- Data Mesh: 3 domains — retail_sales, retail_customer, retail_product
- Each domain has: bronze / silver / gold / serving schemas in Unity Catalog
- Table format: Delta Lake + UniForm (Iceberg metadata on S3)
- Governance: Unity Catalog (ABAC tags, masking policies, auto-lineage)
- Serving layer: pre-aggregated tables for agents and dashboards
- ML: MLflow + Spark ML, Feature Store (Phase 2)
- Agents: LangGraph + Bedrock on EKS, MCP server (Phase 3)
- Knowledge graph: product taxonomy (Phase 3)
- Agentic RAG: Databricks Vector Search + pgvector (Phase 3)
- Observability: Prometheus + Grafana (Phase 4)

## Folder purpose — what goes where
- terraform/: all cloud infrastructure IaC (S3, Unity Catalog, EKS, IAM, warehouse)
- terraform/modules/: reusable Terraform modules one per service
- terraform/envs/: per-environment variable files (dev/staging/prod)
- notebooks/ingestion/: Auto Loader Bronze ingestion notebooks
- notebooks/dlt/: Delta Live Tables pipeline notebooks (Bronze to Silver to Gold)
- notebooks/serving/: serving layer notebooks (pre-aggregated tables, caching, OPTIMIZE)
- notebooks/governance/: Unity Catalog setup (tags, masking policies, grants)
- notebooks/utils/: shared helper functions used across notebooks
- ml/features/: Spark ML feature engineering, Feature Store registration
- ml/training/: XGBoost and KMeans model training scripts, MLflow experiments
- ml/serving/: model serving configs (Databricks Model Serving, SageMaker, EKS FastAPI)
- agents/sales/: Sales Analytics Agent (LangGraph, SQL tools)
- agents/customer/: Customer Insights Agent (LangGraph, Vector Search tools)
- agents/inventory/: Inventory Demand Agent (LangGraph, knowledge graph, forecast tools)
- agents/data_quality/: Data Quality Agent (LangGraph, DLT monitoring tools)
- agents/rag/: Retail Knowledge Agent (Agentic RAG, Vector Search, pgvector)
- mcp/: Databricks MCP server — exposes Gold tables as MCP resources
- monitoring/prometheus/: Prometheus scrape configs and alert rules
- monitoring/grafana/: Grafana dashboard JSON definitions
- monitoring/evals/: LLM eval scripts, golden set Q&A pairs, RAGAS eval
- prompts/: versioned YAML prompt templates — one per agent
- tests/unit/: unit tests for DLT transformations and agent tools
- tests/integration/: integration tests for pipeline end-to-end
- tests/evals/: agent golden set evaluation (runs in CI)
- .github/workflows/: GitHub Actions CI/CD workflows
- docs/adrs/: Architecture Decision Records — one per major decision
- docs/phase1_data_engineering.md: Phase 1 documentation (filled after phase)
- docs/phase2_ml_engineering.md: Phase 2 documentation (filled after phase)
- docs/phase3_agent_engineering.md: Phase 3 documentation (filled after phase)
- docs/phase4_mlops_llmops.md: Phase 4 documentation (filled after phase)

## Current phase: Phase 1 — Data Engineering
Deliverables:
- Terraform: S3 buckets (raw, iceberg, mlflow), Unity Catalog 3 catalogs,
  12 schemas, SQL warehouse, IAM role for S3 access
- Auto Loader ingestion notebook (Bronze layer)
- DLT pipeline: Bronze to Silver to Gold star schema
- Serving schema: monthly_revenue_summary, top_products_by_country,
  customer_360_current (pre-aggregated, Z-ORDERed, cached)
- Delta Cache + OPTIMIZE + Z-ORDER + Auto Optimize on all Gold tables
- GitHub Actions CI/CD: terraform plan on PR, terraform apply on merge to main

## Rules — always follow these
- Python and SQL only — no Scala
- Everything cloud-native — no local data processing
- Auto-terminate all clusters after use
- Never commit: .env, kaggle.json, *.tfvars, *.key, *.pem
- Every ADR goes in docs/adrs/
- Secrets go in AWS Secrets Manager — never in code or env files
- Blueprint-governed: every decision maps to AI Platform Engineering Blueprint

## Stack per phase
Phase 1: Terraform, Auto Loader, DLT, Delta Lake, Unity Catalog, GitHub Actions
Phase 2: Spark ML, MLflow, Feature Store, Databricks Model Serving
Phase 3: LangGraph, AWS Bedrock, EKS, Docker, DynamoDB, Vector Search, pgvector, MCP
Phase 4: Prometheus, Grafana, RAGAS, MLflow Registry, GitHub Actions evals
