#!/usr/bin/env python3
"""
Import data from CSV files into MySQL database.

Usage:
    python import_data.py --products data/processed/products.csv --interactions data/processed/interactions.csv
    python import_data.py  # uses default paths

Default paths:
    --products:   data/processed/products.csv
    --interactions: data/processed/interactions.csv
"""

import argparse
import os
import sys
from datetime import datetime

import pandas as pd
import pymysql

# Add project root to sys.path to import backend modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.config import DB_CONFIG

CHUNK_SIZE = 1000  # Số dòng insert mỗi batch


def get_connection():
    """Tạo kết nối MySQL."""
    return pymysql.connect(**DB_CONFIG)


def import_products(conn, csv_path):
    """Import products.csv vào bảng products."""
    print(f"[PRODUCTS] Reading {csv_path} ...")
    if not os.path.exists(csv_path):
        print(f"[ERROR] File not found: {csv_path}")
        return

    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    print(f"[PRODUCTS] Total rows: {len(df)}")

    # Chuẩn bị cột
    expected_cols = ["product_id", "title", "brand", "price", "image",
                     "average_rating", "rating_number", "text"]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = ""  # thêm cột trống nếu thiếu

    # Chuyển đổi dữ liệu
    df["average_rating"] = pd.to_numeric(df["average_rating"], errors="coerce").fillna(0)
    df["rating_number"] = pd.to_numeric(df["rating_number"], errors="coerce").fillna(0).astype(int)
    df["review_context"] = df["text"]  # copy text vào review_context

    cursor = conn.cursor()
    inserted = 0
    skipped = 0
    batch = []

    for idx, row in df.iterrows():
        product_id = str(row["product_id"]).strip()
        if not product_id:
            skipped += 1
            continue

        batch.append((
            product_id,
            str(row["title"])[:65535],
            str(row["brand"])[:255],
            str(row["price"])[:64],
            str(row["image"])[:65535],
            float(row["average_rating"]),
            int(row["rating_number"]),
            str(row["text"])[:65535],
            str(row["review_context"])[:65535]
        ))

        if len(batch) >= CHUNK_SIZE:
            inserted += _insert_products_batch(cursor, batch)
            batch = []
            conn.commit()
            print(f"  [PRODUCTS] Inserted {inserted} products so far ...")

    if batch:
        inserted += _insert_products_batch(cursor, batch)
        conn.commit()

    print(f"[PRODUCTS] Done: inserted {inserted}, skipped {skipped}.")
    cursor.close()


def _insert_products_batch(cursor, batch):
    sql = """
        INSERT IGNORE INTO products
        (product_id, title, brand, price, image, average_rating, rating_number, text, review_context)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    cursor.executemany(sql, batch)
    return cursor.rowcount


def import_interactions(conn, csv_path):
    """Import interactions.csv vào bảng interactions."""
    print(f"[INTERACTIONS] Reading {csv_path} ...")
    if not os.path.exists(csv_path):
        print(f"[ERROR] File not found: {csv_path}")
        return

    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    print(f"[INTERACTIONS] Total rows: {len(df)}")

    # Các cột cần thiết
    expected_cols = ["user_id", "product_id", "rating", "review_text",
                     "summary", "timestamp", "verified", "vote"]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = ""

    # Chuyển đổi kiểu
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(0)
    df["verified"] = pd.to_numeric(df["verified"], errors="coerce").fillna(0).astype(int)
    df["vote"] = pd.to_numeric(df["vote"], errors="coerce").fillna(0).astype(int)

    # Xử lý timestamp: nếu là số giữ nguyên, nếu chuỗi ngày thì chuyển thành timestamp
    def parse_timestamp(val):
        if not val or pd.isna(val):
            return 0
        val = str(val).strip()
        # Nếu là số
        if val.isdigit():
            return int(val)
        # Thử parse datetime
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d"):
            try:
                dt = datetime.strptime(val, fmt)
                return int(dt.timestamp())
            except ValueError:
                continue
        return 0

    df["timestamp"] = df["timestamp"].apply(parse_timestamp)

    cursor = conn.cursor()
    inserted = 0
    skipped = 0
    batch = []

    for idx, row in df.iterrows():
        user_id = str(row["user_id"]).strip()
        product_id = str(row["product_id"]).strip()
        if not user_id or not product_id:
            skipped += 1
            continue

        batch.append((
            user_id,
            product_id,
            float(row["rating"]),
            str(row["review_text"])[:65535],
            str(row["summary"])[:65535],
            int(row["timestamp"]),
            int(row["verified"]),
            int(row["vote"])
        ))

        if len(batch) >= CHUNK_SIZE:
            inserted += _insert_interactions_batch(cursor, batch)
            batch = []
            conn.commit()
            print(f"  [INTERACTIONS] Inserted {inserted} interactions so far ...")

    if batch:
        inserted += _insert_interactions_batch(cursor, batch)
        conn.commit()

    print(f"[INTERACTIONS] Done: inserted {inserted}, skipped {skipped}.")
    cursor.close()


def _insert_interactions_batch(cursor, batch):
    sql = """
        INSERT IGNORE INTO interactions
        (user_id, product_id, rating, review_text, summary, timestamp, verified, vote)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    cursor.executemany(sql, batch)
    return cursor.rowcount


def main():
    parser = argparse.ArgumentParser(description="Import data from CSV to MySQL")
    parser.add_argument(
        "--products",
        default="data/processed/products.csv",
        help="Path to products.csv (default: data/processed/products.csv)"
    )
    parser.add_argument(
        "--interactions",
        default="data/processed/interactions.csv",
        help="Path to interactions.csv (default: data/processed/interactions.csv)"
    )
    args = parser.parse_args()

    print("Connecting to database ...")
    conn = get_connection()
    try:
        import_products(conn, args.products)
        import_interactions(conn, args.interactions)
    except Exception as e:
        print(f"ERROR during import: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

    print("\n Import completed successfully.")
    print("Now you can run: python pipeline/08_test_recommendation.py")


if __name__ == "__main__":
    main()