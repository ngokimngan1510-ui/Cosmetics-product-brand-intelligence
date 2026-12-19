
from collections import defaultdict

import pyodbc


CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=MSI\MSSQLSERVER01;"
    "DATABASE=KhoDL;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def norm(value):
    return "" if value is None else str(value).strip().casefold()


def to_float(value):
    if value is None or str(value).strip() == "":
        return None
    return float(value)


def main():
    print("=== SYNC BRAND SUMMARY ===")

    with pyodbc.connect(
        CONNECTION_STRING,
        timeout=15,
    ) as conn:
        cursor = conn.cursor()

        try:
            # Read staging data; aggregate in Python to keep
            # the SQL queries simple and lightweight.
            cursor.execute("""
                SELECT brand_name, review_rating,
                       brand_score, brand_label
                FROM dbo.stg_processed_reviews
            """)
            rows = cursor.fetchall()

            if not rows:
                raise RuntimeError("Staging table is empty.")

            # Resolve brand names to existing dimension IDs.
            cursor.execute("""
                SELECT brand_id, brand_name
                FROM dbo.Dim_Brand
            """)

            brand_map = {
                norm(name): str(brand_id).strip()
                for brand_id, name in cursor.fetchall()
            }

            summaries = defaultdict(lambda: {
                "total": 0,
                "rating_sum": 0.0,
                "rating_count": 0,
                "sentiment_sum": 0.0,
                "sentiment_count": 0,
                "positive": 0,
                "negative": 0,
                "neutral": 0,
            })

            for brand_name, rating, score, label in rows:
                key = norm(brand_name)

                if not key or key not in brand_map:
                    raise RuntimeError(
                        f"Brand has no Dim_Brand mapping: {brand_name!r}"
                    )

                item = summaries[key]
                item["total"] += 1

                rating_value = to_float(rating)
                score_value = to_float(score)
                label_value = norm(label)

                if rating_value is not None:
                    item["rating_sum"] += rating_value
                    item["rating_count"] += 1

                if score_value is not None:
                    item["sentiment_sum"] += score_value
                    item["sentiment_count"] += 1

                if label_value == "positive":
                    item["positive"] += 1
                elif label_value == "negative":
                    item["negative"] += 1
                elif label_value == "neutral":
                    item["neutral"] += 1
                else:
                    raise RuntimeError(
                        f"Unexpected sentiment label: {label!r}"
                    )

            # Read existing summary rows.
            cursor.execute("""
                SELECT SummaryID, brand_id
                FROM dbo.FactBrandSummary
            """)
            existing_rows = cursor.fetchall()

            summary_by_brand = defaultdict(list)
            existing_pairs = set()

            for summary_id, brand_id in existing_rows:
                summary_id = str(summary_id).strip()
                brand_id = str(brand_id).strip()

                summary_by_brand[norm(brand_id)].append(summary_id)
                existing_pairs.add(
                    (norm(brand_id), norm(summary_id))
                )

            # Ambiguous historical summaries must be resolved
            # before updating, so do not accidentally duplicate totals.
            duplicates = {
                brand_id: ids
                for brand_id, ids in summary_by_brand.items()
                if len(ids) > 1
            }

            if duplicates:
                raise RuntimeError(
                    "More than one summary row exists for a brand. "
                    "No changes committed. Inspect FactBrandSummary first: "
                    f"{duplicates}"
                )

            updates = []
            inserts = []

            for brand_key, item in summaries.items():
                brand_id = brand_map[brand_key]

                avg_rating = (
                    item["rating_sum"] / item["rating_count"]
                    if item["rating_count"] else None
                )

                avg_sentiment = (
                    item["sentiment_sum"] / item["sentiment_count"]
                    if item["sentiment_count"] else None
                )

                values = (
                    avg_rating,
                    avg_sentiment,
                    item["total"],
                    item["positive"],
                    item["negative"],
                    item["neutral"],
                )

                old_ids = summary_by_brand.get(norm(brand_id), [])

                if old_ids:
                    updates.append(
                        values + (old_ids[0], brand_id)
                    )
                else:
                    # Generate a summary ID that does not collide
                    # with an existing (brand_id, SummaryID) pair.
                    summary_id = f"PY_ALL_{brand_id}"
                    suffix = 1

                    while (
                        norm(brand_id),
                        norm(summary_id),
                    ) in existing_pairs:
                        summary_id = f"PY_ALL_{brand_id}_{suffix}"
                        suffix += 1

                    existing_pairs.add(
                        (norm(brand_id), norm(summary_id))
                    )

                    inserts.append(
                        (summary_id, brand_id) + values
                    )

            update_sql = """
                UPDATE dbo.FactBrandSummary
                SET AvgRating = ?,
                    AvgSentiment = ?,
                    TotalReviews = ?,
                    PositiveCount = ?,
                    NegativeCount = ?,
                    NeutralCount = ?
                WHERE SummaryID = ?
                  AND brand_id = ?
            """

            insert_sql = """
                INSERT INTO dbo.FactBrandSummary (
                    SummaryID, brand_id, AvgRating, AvgSentiment,
                    TotalReviews, PositiveCount, NegativeCount,
                    NeutralCount
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """

            if updates:
                cursor.executemany(update_sql, updates)

            if inserts:
                cursor.executemany(insert_sql, inserts)

            cursor.execute("""
                SELECT COUNT(*)
                FROM dbo.FactBrandSummary
            """)
            total_summary_rows = cursor.fetchone()[0]

            conn.commit()

            print("\n=== BRAND SUMMARY SYNC SUCCESSFUL ===")
            print(f"Staging reviews processed: {len(rows):,}")
            print(f"Brands summarized: {len(summaries)}")
            print(f"Summary rows updated: {len(updates)}")
            print(f"Summary rows inserted: {len(inserts)}")
            print(f"Total FactBrandSummary rows: {total_summary_rows}")

        except Exception:
            conn.rollback()
            print("Summary sync failed. Changes rolled back.")
            raise


if __name__ == "__main__":
    main()
