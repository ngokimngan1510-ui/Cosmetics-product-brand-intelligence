# Project Overview — Cosmetics Product & Brand Intelligence

## Summary

**Cosmetics Product & Brand Intelligence** is a Business Intelligence portfolio project that analyzes cosmetics product reviews to compare brand indicators, understand customer sentiment, and identify products that may warrant further investigation.

The workflow uses Python for data preparation, SQL Server for structured storage, and Power BI for reporting.

## Business problem

Star ratings alone may not fully represent customer experience. The project combines ratings with text-based sentiment indicators, where available, to support a more contextual view of brand and product performance.

Key questions include:
- How do review sentiment indicators differ across brands?
- How do brand-level indicators change over time?
- Which products have lower average ratings or a notable volume of negative reviews?
- How should review volume be considered when interpreting these metrics?

## Objectives

- Prepare and standardize review data for analysis.
- Create analytical fields using the existing Python pipeline.
- Store data in SQL Server using dimension, fact, staging and summary tables.
- Build a Power BI dashboard for KPIs, time trends, brand comparison and product-level investigation.
- Communicate findings in business terms rather than focusing only on technical implementation.

## Data workflow

```text
Raw review data
      ↓
Python data preparation and sentiment-related fields
      ↓
Processed CSV files and data-quality output
      ↓
SQL Server (KhoDL)
      ↓
Power BI dashboard
```

## Technology

- Python and pandas
- SQL Server
- Power BI and DAX
- Git and GitHub

Keep this list aligned with the tools actually used in the final project.

## Dashboard scope

The report has been designed to include brand and time filters, review count, average rating, sentiment indicators, BHI trend analysis, brand/product decomposition, and a product attention table. Update this list to reflect the final saved Power BI report.

## Expected business value

The dashboard is intended to help users compare brands, spot products for further review, and explore changes over time. These are intended decision-support benefits, not claims of proven revenue or operational improvement.

## Limitations

- The dataset may not represent all customers.
- Automated sentiment analysis can misinterpret sarcasm, negation, mixed-language text and context.
- BHI is a project-specific indicator; document its formula and do not present it as an industry standard without validation.
- Observed trends do not prove causation.
- Data sharing must comply with the source license and applicable privacy requirements.

## Portfolio positioning

This project demonstrates a business-oriented workflow across data preparation, relational modeling, KPI definition and dashboard communication, with a focus on Business Intelligence and business analysis.
