
from pathlib import Path

import pandas as pd
import pyodbc


# ==================================================
# 1. CONFIGURATION
# ==================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

CSV_PATH = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "processed_reviews.csv"
)

EXPECTED_COLUMNS = [
    "product_id",
    "brand_name",
    "review_id",
    "review_title",
    "review_text",
    "author",
    "review_date",
    "review_rating",
    "is_a_buyer",
    "pro_user",
    "original_review_label",
    "product_title",
    "mrp",
    "price",
    "product_rating",
    "product_rating_count",
    "product_tags",
    "product_url",
    "year",
    "month",
    "day",
    "quarter",
    "weekday",
    "review_length",
    "word_count",
    "product_type",
    "price_segment",
    "text_sentiment_score",
    "normalized_rating_score",
    "brand_score",
    "brand_label",
]

TABLE_NAME = "dbo.stg_processed_reviews"

CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=MSI\MSSQLSERVER01;"
    "DATABASE=KhoDL;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


# ==================================================
# 2. READ AND VALIDATE CSV
# ==================================================

def main():
    print("=== COSMETICS ETL: CSV TO SQL SERVER ===")

    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"Cannot find input CSV: {CSV_PATH}"
        )

    print(f"Input file: {CSV_PATH}")

    # Read all columns as text to preserve identifiers
    # and avoid unintended type conversion at this stage.
    df = pd.read_csv(
        CSV_PATH,
        dtype=str,
        encoding="utf-8-sig",
        keep_default_na=False,
        na_filter=False,
        on_bad_lines="error",
    )

    if list(df.columns) != EXPECTED_COLUMNS:
        missing = sorted(
            set(EXPECTED_COLUMNS) - set(df.columns)
        )
        extra = sorted(
            set(df.columns) - set(EXPECTED_COLUMNS)
        )

        raise ValueError(
            "CSV columns do not match the expected schema.\n"
            f"Missing columns: {missing}\n"
            f"Extra columns: {extra}\n"
            f"Actual column count: {len(df.columns)}"
        )

    print(f"CSV rows: {len(df):,}")
    print(f"CSV columns: {len(df.columns)}")

    # Check whether the review text was parsed correctly.
    print("\nSample review text:")
    for value in df["review_text"].head(3):
        print(repr(value[:200]))

    if df.empty:
        raise ValueError("CSV contains no data rows.")

    # Convert empty strings to SQL NULL.
    df = df.astype(object).where(df.ne(""), None)

    rows = list(
        df[EXPECTED_COLUMNS].itertuples(
            index=False,
            name=None,
        )
    )

    # ==================================================
    # 3. CONNECT TO SQL SERVER
    # ==================================================

    print("\nConnecting to SQL Server...")

    with pyodbc.connect(
        CONNECTION_STRING,
        timeout=15,
    ) as conn:

        cursor = conn.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM dbo.stg_processed_reviews"
        )
        current_rows = cursor.fetchone()[0]

        print(f"Current staging rows: {current_rows:,}")

        # Do not append accidentally to an already populated table.
        if current_rows != 0:
            raise RuntimeError(
                "Staging table is not empty. "
                "No data was inserted. Check the table first."
            )

        # Confirm the destination table has the expected columns.
        cursor.execute("""
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = 'dbo'
              AND TABLE_NAME = 'stg_processed_reviews'
            ORDER BY ORDINAL_POSITION
        """)

        actual_sql_columns = [
            row[0] for row in cursor.fetchall()
        ]

        if actual_sql_columns != EXPECTED_COLUMNS:
            raise ValueError(
                "SQL staging table schema does not match CSV.\n"
                f"SQL columns: {actual_sql_columns}"
            )

        # ==================================================
        # 4. INSERT IN BATCHES
        # ==================================================

        column_sql = ", ".join(
            f"[{column}]" for column in EXPECTED_COLUMNS
        )
        placeholders = ", ".join(
            "?" for _ in EXPECTED_COLUMNS
        )

        insert_sql = (
            f"INSERT INTO {TABLE_NAME} "
            f"({column_sql}) "
            f"VALUES ({placeholders})"
        )

        batch_size = 500
        inserted = 0

        try:
            for start in range(0, len(rows), batch_size):
                batch = rows[start:start + batch_size]

                cursor.executemany(insert_sql, batch)
                inserted += len(batch)

                print(
                    f"Prepared {inserted:,}/{len(rows):,} rows"
                )

            cursor.execute(
                "SELECT COUNT(*) "
                "FROM dbo.stg_processed_reviews"
            )
            database_rows = cursor.fetchone()[0]

            if database_rows != len(df):
                raise RuntimeError(
                    "Row-count mismatch: "
                    f"CSV={len(df):,}, SQL={database_rows:,}"
                )

            conn.commit()

            print("\n=== LOAD SUCCESSFUL ===")
            print(f"CSV rows: {len(df):,}")
            print(f"SQL rows: {database_rows:,}")
            print("Transaction committed.")

        except Exception:
            conn.rollback()
            print(
                "Load failed. Transaction rolled back."
            )
            raise


if __name__ == "__main__":
    main()
