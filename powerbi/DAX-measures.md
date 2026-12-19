# Suggested Power BI measures

Create these measures after importing `processed_reviews.csv` as a table named `processed_reviews`. Rename the table in Power BI if needed.

```DAX
Total Reviews = COUNTROWS(processed_reviews)

Average Rating = AVERAGE(processed_reviews[review_rating])

Average Sentiment = AVERAGE(processed_reviews[brand_score])

Positive Reviews =
CALCULATE([Total Reviews], processed_reviews[brand_label] = "positive")

Negative Reviews =
CALCULATE([Total Reviews], processed_reviews[brand_label] = "negative")

Neutral Reviews =
CALCULATE([Total Reviews], processed_reviews[brand_label] = "neutral")

Positive Review % = DIVIDE([Positive Reviews], [Total Reviews], 0)

Negative Review % = DIVIDE([Negative Reviews], [Total Reviews], 0)
```

Format the percentage measures as Percentage. Use `brand_name`, `product_title`, `year`, `month`, `brand_label`, and `price_segment` as slicers where relevant. Verify field names after importing the CSV.
