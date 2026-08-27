import os
import sys
import pandas as pd
from sqlalchemy import create_engine, text


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _PROJECT_ROOT)

from backend.config import DATABASE_URL

PROCESSED_DIR = os.path.join(_PROJECT_ROOT, "data", "processed")

FILES = {
    "products": "products_embedded.csv",
    "interactions": "interactions.csv",
    "taxonomy_nodes": "taxonomy_nodes_embedded.csv",
    "product_taxonomy_mapping": "product_taxonomy_mapping.csv",
}


def import_csv(engine, table_name, filename):
    path = os.path.join(PROCESSED_DIR, filename)

    if not os.path.exists(path):
        raise FileNotFoundError(path)

    print("=" * 80)
    print(f"[LOAD] {path}")

    df = pd.read_csv(path)

    if table_name == "product_taxonomy_mapping":
        if "rank" in df.columns:
            df = df.rename(columns={"rank": "rank_num"})

    print(f"[INFO] CSV rows: {len(df)}")
    print(f"[INFO] CSV columns: {list(df.columns)}")

    with engine.begin() as conn:
        print(f"[CLEAR] {table_name}")
        conn.execute(text(f"DELETE FROM {table_name}"))

    print(f"[IMPORT] {table_name}")

    df.to_sql(
        name=table_name,
        con=engine,
        if_exists="append",
        index=False,
        chunksize=500,
        method=None,
    )

    with engine.connect() as conn:
        count = conn.execute(
            text(f"SELECT COUNT(*) FROM {table_name}")
        ).scalar()

    print(f"[DONE] {table_name}: {count} rows in MySQL")


def main():
    engine = create_engine(DATABASE_URL)

    for table_name, filename in FILES.items():
        import_csv(engine, table_name, filename)

    print("=" * 80)
    print("[ALL DONE] Imported all CSV files to MySQL")


if __name__ == "__main__":
    main()