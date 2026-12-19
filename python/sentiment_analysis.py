"""Reproducible ETL + sentiment pipeline for Nykaa cosmetics reviews.

Composite score = 70% TextBlob polarity + 30% normalized review rating.
The +/- 0.05 label thresholds are configurable assumptions because the
surviving report did not specify the exact original thresholds.
"""
from pathlib import Path
import json
import re
import pandas as pd
from textblob import TextBlob

ROOT = Path(__file__).resolve().parents[1]
INPUT_FILE = ROOT / "data" / "raw" / "cosmetics_product_reviews.csv"
OUTPUT_DIR = ROOT / "data" / "processed"
POSITIVE_THRESHOLD = 0.05
NEGATIVE_THRESHOLD = -0.05

COLUMN_RENAMES = {
    "review_title.": "review_title", "is_a_buyer.": "is_a_buyer",
    "pro_user.": "pro_user", "review_label.": "original_review_label",
    "mrp.": "mrp", "price.": "price", "product_rating.": "product_rating",
    "product_rating_count.": "product_rating_count", "product_tags.": "product_tags",
    "product_url.": "product_url",
}

def normalize_column_name(name: str) -> str:
    name = re.sub(r"\s+", " ", str(name)).strip()
    return name

def clean_price(series: pd.Series) -> pd.Series:
    cleaned = (series.astype("string").str.replace(r"[^\d.]", "", regex=True)
               .replace("", pd.NA))
    return pd.to_numeric(cleaned, errors="coerce")

def text_polarity(value) -> float:
    if pd.isna(value) or not str(value).strip():
        return 0.0
    return float(TextBlob(str(value)).sentiment.polarity)

def classify_sentiment(score) -> str:
    if pd.isna(score):
        return "unknown"
    if score > POSITIVE_THRESHOLD:
        return "positive"
    if score < NEGATIVE_THRESHOLD:
        return "negative"
    return "neutral"

def main() -> None:
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Raw CSV not found: {INPUT_FILE}\nPut the downloaded source file at data/raw/cosmetics_product_reviews.csv"
        )
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(INPUT_FILE, low_memory=False)
    input_rows = len(df)
    df.columns = [normalize_column_name(c) for c in df.columns]
    df = df.rename(columns=COLUMN_RENAMES)

    required = {"review_id", "brand_name", "review_text", "review_date", "review_rating", "product_title"}
    missing_columns = sorted(required - set(df.columns))
    if missing_columns:
        raise ValueError(f"Required columns missing: {missing_columns}. Available: {df.columns.tolist()}")

    # Trim text but preserve nulls so quality checks remain meaningful.
    text_columns = [c for c in ["brand_name", "review_title", "review_text", "author",
                     "product_title", "original_review_label", "product_tags", "product_url"] if c in df]
    for col in text_columns:
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA)

    rows_before_exact_dedup = len(df)
    df = df.drop_duplicates()
    exact_duplicates_removed = rows_before_exact_dedup - len(df)
    duplicate_review_ids_removed = int(df["review_id"].duplicated(keep="first").sum())
    df = df.drop_duplicates(subset=["review_id"], keep="first")

    df["review_rating"] = pd.to_numeric(df["review_rating"], errors="coerce")
    if "product_rating" in df:
        df["product_rating"] = pd.to_numeric(df["product_rating"], errors="coerce")
    for col in ["price", "mrp"]:
        if col in df:
            df[col] = clean_price(df[col])
    if "product_rating_count" in df:
        df["product_rating_count"] = pd.to_numeric(df["product_rating_count"], errors="coerce")

    rows_before_rating_filter = len(df)
    df = df[df["review_rating"].between(1, 5, inclusive="both")].copy()
    invalid_rating_rows_removed = rows_before_rating_filter - len(df)
    df["brand_name"] = df["brand_name"].str.title()
    df["review_date"] = pd.to_datetime(df["review_date"], errors="coerce")
    df["year"] = df["review_date"].dt.year.astype("Int64")
    df["month"] = df["review_date"].dt.month.astype("Int64")
    df["day"] = df["review_date"].dt.day.astype("Int64")
    df["quarter"] = df["review_date"].dt.quarter.astype("Int64")
    df["weekday"] = df["review_date"].dt.day_name()
    df["review_length"] = df["review_text"].fillna("").astype(str).str.len()
    df["word_count"] = df["review_text"].fillna("").astype(str).str.split().str.len()
    df["product_type"] = df["product_title"].astype("string").str.split(r"[-:]", n=1).str[0].str.strip()
    if "price" in df:
        df["price_segment"] = pd.cut(df["price"], bins=[-float("inf"), 500, 1500, 3000, float("inf")],
                                     labels=["Budget", "Mid-range", "Premium", "High-end"])

    # Sentiment method from the project report, reconstructed as a transparent rule.
    df["text_sentiment_score"] = df["review_text"].apply(text_polarity)
    df["normalized_rating_score"] = ((df["review_rating"] - 1) / 4) * 2 - 1
    df["brand_score"] = (0.70 * df["text_sentiment_score"] + 0.30 * df["normalized_rating_score"]).clip(-1, 1)
    df["brand_label"] = df["brand_score"].apply(classify_sentiment)

    brand_summary = df.groupby("brand_name", dropna=False).agg(
        AvgRating=("review_rating", "mean"), AvgSentiment=("brand_score", "mean"),
        AvgTextSentiment=("text_sentiment_score", "mean"), TotalReviews=("review_id", "count"),
        PositiveCount=("brand_label", lambda s: int((s == "positive").sum())),
        NegativeCount=("brand_label", lambda s: int((s == "negative").sum())),
        NeutralCount=("brand_label", lambda s: int((s == "neutral").sum())),
        AvgPrice=("price", "mean") if "price" in df else ("review_rating", "size"),
    ).reset_index().rename(columns={"brand_name": "Brand"})
    brand_summary["PositiveRatePct"] = (brand_summary["PositiveCount"] / brand_summary["TotalReviews"] * 100).round(2)
    brand_summary["NegativeRatePct"] = (brand_summary["NegativeCount"] / brand_summary["TotalReviews"] * 100).round(2)
    brand_summary = brand_summary.sort_values(["AvgSentiment", "TotalReviews"], ascending=[False, False])

    product_summary = df.groupby(["brand_name", "product_title"], dropna=False).agg(
        AvgRating=("review_rating", "mean"), AvgSentiment=("brand_score", "mean"),
        TotalReviews=("review_id", "count"), PositiveCount=("brand_label", lambda s: int((s == "positive").sum())),
        NegativeCount=("brand_label", lambda s: int((s == "negative").sum())),
        NeutralCount=("brand_label", lambda s: int((s == "neutral").sum())),
    ).reset_index().rename(columns={"brand_name": "Brand", "product_title": "Product"})

    quality = {
        "input_file": INPUT_FILE.name,
        "input_rows": int(input_rows),
        "rows_after_processing": int(len(df)),
        "exact_duplicate_rows_removed": int(exact_duplicates_removed),
        "duplicate_review_ids_removed": int(duplicate_review_ids_removed),
        "rows_removed_for_missing_or_invalid_rating": int(invalid_rating_rows_removed),
        "missing_review_text_after_processing": int(df["review_text"].isna().sum()),
        "missing_review_date_after_parsing": int(df["review_date"].isna().sum()),
        "brand_count": int(df["brand_name"].nunique(dropna=True)),
        "product_count": int(df["product_title"].nunique(dropna=True)),
        "sentiment_label_counts": {str(k): int(v) for k, v in df["brand_label"].value_counts(dropna=False).items()},
        "score_formula": "0.70 * text_sentiment_score + 0.30 * normalized_rating_score",
        "label_thresholds": {"positive_if_greater_than": POSITIVE_THRESHOLD,
                              "negative_if_less_than": NEGATIVE_THRESHOLD,
                              "otherwise": "neutral"},
        "notes": ["Label thresholds +/-0.05 are assumptions; original thresholds were not specified in the surviving report.",
                  "TextBlob is a general-purpose lexicon method; review language and sarcasm can reduce accuracy.",
                  "Rows without valid 1-5 review_rating are excluded; missing review text is assigned polarity 0."],
    }
    df.to_csv(OUTPUT_DIR / "processed_reviews.csv", index=False, encoding="utf-8-sig")
    brand_summary.to_csv(OUTPUT_DIR / "brand_summary.csv", index=False, encoding="utf-8-sig")
    product_summary.to_csv(OUTPUT_DIR / "product_summary.csv", index=False, encoding="utf-8-sig")
    (OUTPUT_DIR / "data_quality_report.json").write_text(json.dumps(quality, ensure_ascii=False, indent=2), encoding="utf-8")
    print("=== PIPELINE COMPLETE ===")
    print(json.dumps(quality, ensure_ascii=False, indent=2))
    print(f"\nSaved outputs to: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
