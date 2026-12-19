
from pathlib import Path
import re

import pandas as pd
import pyodbc


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = PROJECT_DIR / "data" / "processed" / "processed_reviews.csv"

CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=MSI\MSSQLSERVER01;"
    "DATABASE=KhoDL;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def norm(value):
    """Normalize text for matching without changing stored values."""
    if value is None:
        return ""
    return str(value).strip().casefold()


def main():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"CSV not found: {CSV_PATH}")

    print("Reading processed CSV...")

    df = pd.read_csv(
        CSV_PATH,
        usecols=["product_id", "brand_name", "product_title"],
        dtype=str,
        encoding="utf-8-sig",
        keep_default_na=False,
    )

    df["product_id"] = df["product_id"].str.strip()
    df["brand_name"] = df["brand_name"].str.strip()
    df["product_title"] = df["product_title"].str.strip()

    df = df[
        (df["product_id"] != "")
        & (df["brand_name"] != "")
    ].copy()

    brands = sorted(
        df["brand_name"].drop_duplicates().tolist(),
        key=norm,
    )

    products = df.drop_duplicates(
        subset=["product_id", "brand_name"],
        keep="first",
    )

    print(f"Unique brands in CSV: {len(brands)}")
    print(f"Unique product-brand pairs: {len(products)}")

    with pyodbc.connect(CONNECTION_STRING, timeout=15) as conn:
        cursor = conn.cursor()

        try:
            # Read existing brands.
            cursor.execute("""
                SELECT brand_id, brand_name
                FROM dbo.Dim_Brand
            """)
            brand_rows = cursor.fetchall()

            brand_map = {
                norm(name): str(brand_id).strip()
                for brand_id, name in brand_rows
            }

            used_ids = {
                str(brand_id).strip().casefold()
                for brand_id, _ in brand_rows
            }

            # Allocate new IDs after the highest existing BR number.
            existing_numbers = []
            for brand_id, _ in brand_rows:
                match = re.fullmatch(
                    r"BR(\d+)",
                    str(brand_id).strip(),
                    re.IGNORECASE,
                )
                if match:
                    existing_numbers.append(int(match.group(1)))

            next_number = max(existing_numbers, default=0) + 1
            new_brands = []

            for brand_name in brands:
                key = norm(brand_name)

                if key in brand_map:
                    continue

                while True:
                    new_id = f"BR{next_number:03d}"
                    next_number += 1

                    if new_id.casefold() not in used_ids:
                        break

                new_brands.append((new_id, brand_name))
                brand_map[key] = new_id
                used_ids.add(new_id.casefold())

            if new_brands:
                cursor.executemany(
                    """
                    INSERT INTO dbo.Dim_Brand (brand_id, brand_name)
                    VALUES (?, ?)
                    """,
                    new_brands,
                )

            print(f"New brands inserted: {len(new_brands)}")

            # Read existing product keys.
            cursor.execute("""
                SELECT product_id, brand_id
                FROM dbo.Dim_Product
            """)

            existing_products = {
                (
                    norm(product_id),
                    norm(brand_id),
                )
                for product_id, brand_id in cursor.fetchall()
            }

            new_products = []

            for product_id, brand_name, product_title in (
                products[
                    ["product_id", "brand_name", "product_title"]
                ].itertuples(index=False, name=None)
            ):
                brand_id = brand_map.get(norm(brand_name))

                if not brand_id:
                    raise RuntimeError(
                        f"No brand mapping found for {brand_name!r}"
                    )

                product_key = (
                    norm(product_id),
                    norm(brand_id),
                )

                if product_key in existing_products:
                    continue

                new_products.append(
                    (
                        product_id,
                        product_title or None,
                        brand_id,
                    )
                )
                existing_products.add(product_key)

            if new_products:
                cursor.executemany(
                    """
                    INSERT INTO dbo.Dim_Product
                        (product_id, product_title, brand_id)
                    VALUES (?, ?, ?)
                    """,
                    new_products,
                )

            # Validate and commit as one transaction.
            cursor.execute("SELECT COUNT(*) FROM dbo.Dim_Brand")
            total_brands = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM dbo.Dim_Product")
            total_products = cursor.fetchone()[0]

            conn.commit()

            print("\n=== DIMENSION SYNC COMPLETE ===")
            print(f"New brands inserted: {len(new_brands)}")
            print(f"New products inserted: {len(new_products)}")
            print(f"Total Dim_Brand rows: {total_brands}")
            print(f"Total Dim_Product rows: {total_products}")
            print("Existing records were not deleted or overwritten.")

        except Exception:
            conn.rollback()
            print("Sync failed; changes in this transaction were rolled back.")
            raise


if __name__ == "__main__":
    main()
