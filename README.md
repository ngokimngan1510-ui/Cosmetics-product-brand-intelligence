# Cosmetics Product & Brand Intelligence

**A Business Intelligence Portfolio Project | Python · SQL Server · Power BI**

## 1. Project Overview

Cosmetics Product & Brand Intelligence is a business-oriented analytics project designed to analyze customer reviews of cosmetic products and evaluate brand performance.

The project transforms customer review data into structured information to help identify customer sentiment, compare brands, and detect products that may require further investigation.

Rather than relying solely on numerical ratings, the project combines sentiment expressed in review text with normalized customer ratings to create a review-based brand performance indicator.

## 2. Business Problem

Customer ratings alone may not fully represent customer experience. Two products can receive similar ratings while attracting different feedback in their written reviews.

Businesses need a structured way to:

- Compare customer sentiment across cosmetic brands.
- Monitor brand performance over time.
- Identify products that may require attention.
- Support evidence-based decisions using customer feedback.

## 3. Project Objectives

- Analyze customer reviews and product performance.
- Apply text-based sentiment analysis to written feedback.
- Integrate processed review data into SQL Server.
- Build a Power BI dashboard for brand and product analysis.
- Translate analytical results into actionable business questions.

## 4. Data & Technology

| Component | Technology | Purpose |
|---|---|---|
| Data processing | Python, Pandas | Clean and prepare review data |
| Sentiment analysis | Python | Analyze sentiment in review text |
| Data storage | Microsoft SQL Server | Store structured review and dimension data |
| Data visualization | Power BI | Monitor brand and product performance |
| Source control | Git, GitHub | Manage project files and documentation |

### Dataset Overview

- **61,283** processed customer reviews
- **11** cosmetic brands
- **295** products represented in the product dimension

### Data Source

The dataset used in this project is **Nykaa – Popular Brands Cosmetics & Beauty Products**, sourced from Kaggle.

- **Platform:** Kaggle
- **Dataset:** [Nykaa – Popular Brands Cosmetics & Beauty Products](https://www.kaggle.com/datasets/jithinanievarghese/nykaa-popular-brands-cosmetics-beauty-products)
- **Usage:** The dataset is used to analyze customer reviews, sentiment, product ratings, and brand performance.

The dataset was processed and analyzed using Python, SQL Server, and Power BI. The processed data contains 61,283 reviews across 11 brands and 295 products.
Note: Please check the dataset's license and redistribution conditions before publishing the original or processed data files publicly.

## 5. Solution Workflow

```text
Customer Review Data
        ↓
Python Data Processing
        ↓
Sentiment Analysis & Brand Scoring
        ↓
SQL Server Database
        ↓
Power BI Dashboard
        ↓
Business Insights & Decision Support
```

The workflow separates data preparation, database storage, and reporting to make the analytical process easier to understand and maintain.

## 6. Brand Performance Method

The project combines text sentiment and normalized numerical ratings into a custom brand score:

**Brand Score = 70% × Text Sentiment Score + 30% × Normalized Rating Score**

Written customer feedback receives a higher weight because it provides contextual information beyond a numerical rating.

The score is a project-defined analytical indicator, not an industry-standard metric. Its usefulness depends on the quality of the source reviews, sentiment scoring method, normalization rules, and consistency of the data.

For implementation details, see [`docs/business-rules.md`](docs/business-rules.md).

## 7. Power BI Dashboard

The dashboard is designed to support questions such as:

- How does brand performance change over time?
- Which brands receive more positive or negative feedback?
- Which products should be prioritized for further review?
- Are numerical ratings consistent with sentiment expressed in review text?

### Dashboard Preview

![Power BI Dashboard - Page 1](powerbi/screenshots/page-1-dashboard.png)

The dashboard should be interpreted as a decision-support tool. Any business recommendation should be validated against the underlying review records and relevant business context.

For dashboard details and measures, see [`powerbi/README.md`](powerbi/README.md) and [`powerbi/DAX-measures.md`](powerbi/DAX-measures.md).

## 8. Repository Structure

```text
.
├── PROJECT_OVERVIEW.md
├── data/
│   ├── README.md
│   └── processed/
├── docs/
│   ├── business-rules.md
│   └── database-schema.md
├── python/
│   ├── requirements.txt
│   └── sentiment_analysis.py
├── scripts/
│   ├── load_processed_reviews.py
│   ├── load_fact_reviews.py
│   ├── sync_dimensions.py
│   └── sync_brand_summary.py
└── powerbi/
    ├── README.md
    ├── DAX-measures.md
    └── screenshots/
```

## 9. Key Deliverables

- Processed customer review dataset and data quality report.
- Python sentiment analysis script.
- SQL Server database design and synchronization scripts.
- Power BI dashboard and supporting measures.
- Business rules and project documentation.

## 10. Limitations & Future Improvements

Current analysis is limited by the coverage, quality, and representativeness of the available review data. Text sentiment models may also misinterpret sarcasm, context, or product-specific expressions.

Potential improvements include:

- Validate sentiment labels against manually reviewed samples.
- Add more granular analysis of product attributes and review topics.
- Monitor emerging negative feedback and changes in brand sentiment.
- Improve data refresh automation and dashboard usability.
- Validate business findings with additional data and domain expertise.

## 11. Project Positioning

This project demonstrates business-oriented data analysis, data quality awareness, database integration, KPI design, and dashboard development.

It reflects an interest in translating operational data into understandable insights that support business analysis and decision-making.

---

**Author:** Ngô Thị Kim Ngân  
**Project:** Cosmetics Product & Brand Intelligence
