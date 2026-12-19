
from datetime import datetime
from pathlib import Path

import pyodbc


PROJECT_DIR = Path(__file__).resolve().parent.parent

CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=MSI\MSSQLSERVER01;"
    "DATABASE=KhoDL;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def norm(value):
    return "" if value is None else str(value).strip().casefold()


def clean_text(value):
    if value is None:
        return None
    value = str(value).strip()
    return value if value else None


def to_float(value):
    value = clean_text(value)
    return float(value) if value is not None else None


def to_int(value):
    value = clean_text(value)
    return int(float(value)) if value is not None else None


def to_bool(value):
    value = norm(value)
    if value in ("true", "1", "yes"):
        return True
    if value in ("false", "0", "no"):
        return False
    return None


def parse_date(value):
    value = clean_text(value)
    if value is None:
        raise ValueError("A new review has no review_date.")

    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    ).date()


def run_batches(cursor, sql, rows, batch_size=100):
    for start in range(0, len(rows), batch_size):
        cursor.executemany(
            sql, rows[start:start + batch_size]
        )


def main():
    print("=== SYNC PROCESSED REVIEWS TO FACT ===")

    with pyodbc.connect(
        CONNECTION_STRING,
        timeout=15,
    ) as conn:
        cursor = conn.cursor()

        try:
            # 1. Read processed staging data.
            cursor.execute("""
                SELECT
                    review_id,
                    product_id,
                    brand_name,
                    review_date,
                    review_rating,
                    price,
                    brand_score,
                    brand_label,
                    review_length,
                    author,
                    is_a_buyer,
                    original_review_label
                FROM dbo.stg_processed_reviews
            """)

            staging = cursor.fetchall()
            print(f"Staging rows: {len(staging):,}")

            if not staging:
                raise RuntimeError("Staging table is empty.")

            # 2. Read existing fact keys.
            cursor.execute("""
                SELECT Customer_id, Review_id,
                       product_id, brand_id, Time_id
                FROM dbo.fact_review
            """)

            existing_facts = {}

            for customer_id, review_id, product_id, brand_id, time_id in cursor.fetchall():
                key = norm(review_id)

                if key in existing_facts:
                    raise RuntimeError(
                        "Duplicate Review_id in existing fact table: "
                        f"{review_id}. Stop before changing data."
                    )

                existing_facts[key] = {
                    "customer_id": str(customer_id).strip(),
                    "product_id": norm(product_id),
                    "brand_id": norm(brand_id),
                    "time_id": str(time_id).strip()
                    if time_id is not None else None,
                }

            # 3. Read dimensions already synchronized.
            cursor.execute("""
                SELECT brand_id, brand_name
                FROM dbo.Dim_Brand
            """)

            brand_map = {
                norm(name): str(brand_id).strip()
                for brand_id, name in cursor.fetchall()
            }

            cursor.execute("""
                SELECT product_id, brand_id
                FROM dbo.Dim_Product
            """)

            product_keys = {
                (norm(product_id), norm(brand_id))
                for product_id, brand_id in cursor.fetchall()
            }

            cursor.execute("""
                SELECT Time_id, review_date
                FROM dbo.Dim_Time
            """)

            time_map = {}
            used_time_ids = set()

            for time_id, review_date in cursor.fetchall():
                used_time_ids.add(norm(time_id))
                date_key = str(review_date)[:10]
                time_map.setdefault(date_key, str(time_id).strip())

            cursor.execute("""
                SELECT Customer_id
                FROM dbo.Dim_Customer
            """)

            used_customer_ids = {
                norm(row[0]) for row in cursor.fetchall()
            }

            # 4. Identify duplicates in staging and classify updates/inserts.
            staging_ids = set()
            updates = []
            new_fact_rows = []
            new_time_rows = []
            new_customer_rows = []

            for row in staging:
                (
                    review_id, product_id, brand_name, review_date,
                    rating, price, brand_score, brand_label,
                    review_length, author, is_buyer, original_label
                ) = row

                review_id = clean_text(review_id)
                product_id = clean_text(product_id)
                brand_name = clean_text(brand_name)

                if not review_id or not product_id or not brand_name:
                    raise RuntimeError(
                        "A staging record is missing review_id, "
                        "product_id, or brand_name."
                    )

                review_key = norm(review_id)

                if review_key in staging_ids:
                    raise RuntimeError(
                        f"Duplicate review_id in staging: {review_id}"
                    )

                staging_ids.add(review_key)

                brand_id = brand_map.get(norm(brand_name))
                if not brand_id:
                    raise RuntimeError(
                        f"Brand not found in Dim_Brand: {brand_name}"
                    )

                product_key = (norm(product_id), norm(brand_id))
                if product_key not in product_keys:
                    raise RuntimeError(
                        "Product key not found in Dim_Product: "
                        f"product_id={product_id}, brand={brand_name}"
                    )

                rating_value = to_float(rating)
                price_value = to_float(price)
                score_value = to_float(brand_score)
                label_value = clean_text(brand_label)
                length_value = to_int(review_length)

                old = existing_facts.get(review_key)

                if old is not None:
                    # Preserve the existing foreign keys.
                    # Only update the review measures/labels.
                    if (
                        old["product_id"] != norm(product_id)
                        or old["brand_id"] != norm(brand_id)
                    ):
                        raise RuntimeError(
                            "Product/brand mapping differs for existing "
                            f"review_id={review_id}. No changes committed."
                        )

                    updates.append((
                        rating_value,
                        price_value,
                        score_value,
                        label_value,
                        length_value,
                        old["customer_id"],
                        review_id,
                    ))
                    continue

                # New review: ensure its date exists in Dim_Time.
                review_day = parse_date(review_date)
                date_key = review_day.isoformat()

                time_id = time_map.get(date_key)

                if time_id is None:
                    base_id = "PYT_" + review_day.strftime("%Y%m%d")
                    time_id = base_id
                    suffix = 1

                    while norm(time_id) in used_time_ids:
                        time_id = f"{base_id}_{suffix}"
                        suffix += 1

                    used_time_ids.add(norm(time_id))
                    time_map[date_key] = time_id

                    new_time_rows.append((
                        time_id,
                        review_day,
                        review_day.year,
                        review_day.month,
                        review_day.day,
                        (review_day.month - 1) // 3 + 1,
                    ))

                # The source has no verified unique customer ID.
                # Create a review-level technical ID, not a real customer ID.
                base_customer_id = f"PYREV_{review_id}"
                customer_id = base_customer_id
                suffix = 1

                while norm(customer_id) in used_customer_ids:
                    customer_id = f"{base_customer_id}_{suffix}"
                    suffix += 1

                used_customer_ids.add(norm(customer_id))

                new_customer_rows.append((
                    customer_id,
                    clean_text(author) or "Unknown reviewer",
                    to_bool(is_buyer),
                    clean_text(original_label),
                ))

                new_fact_rows.append((
                    review_id,
                    product_id,
                    brand_id,
                    customer_id,
                    time_id,
                    rating_value,
                    price_value,
                    score_value,
                    label_value,
                    length_value,
                    None,  # Is_MainBrand is unknown for new rows.
                ))

            print(f"Existing reviews to update: {len(updates):,}")
            print(f"New reviews to insert: {len(new_fact_rows):,}")
            print(f"New time records: {len(new_time_rows):,}")
            print(f"New customer/reviewer records: {len(new_customer_rows):,}")

            if not updates and not new_fact_rows:
                raise RuntimeError("No review records were prepared.")

            if not updates:
                raise RuntimeError(
                    "No Review_id matched the existing fact table. "
                    "Stopped to avoid accidentally duplicating the dataset."
                )

            # 5. Write all changes in one transaction.
            if new_time_rows:
                run_batches(
                    cursor,
                    """
                    INSERT INTO dbo.Dim_Time
                        (Time_id, review_date, year, month, day, quarter)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    new_time_rows,
                )

            if new_customer_rows:
                run_batches(
                    cursor,
                    """
                    INSERT INTO dbo.Dim_Customer
                        (Customer_id, Customer_name, IsBuyer, review_label)
                    VALUES (?, ?, ?, ?)
                    """,
                    new_customer_rows,
                )

            if updates:
                run_batches(
                    cursor,
                    """
                    UPDATE dbo.fact_review
                    SET rating = ?,
                        price = ?,
                        sentiment_score = ?,
                        sentiment_label = ?,
                        review_length = ?
                    WHERE Customer_id = ?
                      AND Review_id = ?
                    """,
                    updates,
                )

            if new_fact_rows:
                run_batches(
                    cursor,
                    """
                    INSERT INTO dbo.fact_review
                        (Review_id, product_id, brand_id, Customer_id,
                         Time_id, rating, price, sentiment_score,
                         sentiment_label, review_length, Is_MainBrand)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    new_fact_rows,
                )

            cursor.execute("SELECT COUNT_BIG(*) FROM dbo.fact_review")
            total_fact_rows = cursor.fetchone()[0]

            conn.commit()

            print("\n=== FACT SYNC SUCCESSFUL ===")
            print(f"Updated existing reviews: {len(updates):,}")
            print(f"Inserted new reviews: {len(new_fact_rows):,}")
            print(f"Total fact_review rows: {total_fact_rows:,}")
            print("Transaction committed.")

        except Exception:
            conn.rollback()
            print("Sync failed. Transaction rolled back.")
            raise


if __name__ == "__main__":
    main()
