# Database schema — KhoDL

This document describes the intended role of each table. Confirm the actual SQL Server columns and constraints before treating it as formal schema documentation.

| Table | Intended grain / role |
|---|---|
| `dbo.stg_processed_reviews` | Staging rows from processed data |
| `dbo.Dim_Brand` | One row per brand key |
| `dbo.Dim_Product` | One row per product key |
| `dbo.Dim_Customer` | Reviewer/customer attributes, depending on implementation |
| `dbo.Dim_Time` | Calendar key/date and calendar attributes |
| `dbo.fact_review` | Review-level records |
| `dbo.FactBrandSummary` | Aggregated brand-level metrics |

## Intended Power BI relationships

```text
Dim_Brand    ── 1:* ── fact_review
Dim_Product  ── 1:* ── fact_review
Dim_Time     ── 1:* ── fact_review
Dim_Customer ── 1:* ── fact_review
Dim_Brand    ── 1:* ── FactBrandSummary
```

Prefer active, single-direction relationships from dimensions to facts when dimension keys are unique and key data types match. Avoid a direct Product-to-Brand relationship if it creates an ambiguous filter path; the review fact contains the product and brand keys used for analysis.

## Validation SQL

```sql
SELECT COUNT_BIG(*) AS fact_rows
FROM dbo.fact_review;

SELECT COUNT_BIG(*) AS distinct_reviews
FROM (SELECT DISTINCT Review_id FROM dbo.fact_review) AS d;

SELECT brand_id, COUNT_BIG(*) AS rows_per_brand
FROM dbo.FactBrandSummary
GROUP BY brand_id
ORDER BY brand_id;
```

Adapt column names if your actual schema differs. Do not publish credentials, private connection details or database backup files.
