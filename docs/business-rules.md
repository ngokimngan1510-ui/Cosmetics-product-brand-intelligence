# Business rules and definitions

| Field | Definition | Notes |
|---|---|---|
| `text_sentiment_score` | TextBlob polarity of `review_text`, from -1 to +1 | Empty review text is assigned 0 |
| `normalized_rating_score` | Maps rating 1–5 to -1–+1 | Rating 1 → -1; 3 → 0; 5 → +1 |
| `brand_score` | 70% text polarity + 30% normalized rating | Weighting follows the surviving report |
| `brand_label` | positive / neutral / negative from combined score | ±0.05 thresholds are reconstruction assumptions |
| `review_length` | Number of characters in review text | Empty/missing text → 0 |
| `word_count` | Number of whitespace-separated tokens | Simple count, not linguistic tokenization |
| `price_segment` | Budget ≤500; Mid-range >500–1500; Premium >1500–3000; High-end >3000 | Exploratory cutoffs, should be reviewed with business context |

## Data handling choices

- Exact duplicate rows are removed first.
- If `review_id` repeats, the first row is retained to prevent duplicate counting.
- Records without a valid 1–5 `review_rating` are excluded from the combined score.
- Invalid dates are retained as missing dates so the data-quality report can expose them.
- Original labels, where present, are retained as `original_review_label`; they are not treated as the new sentiment ground truth.
