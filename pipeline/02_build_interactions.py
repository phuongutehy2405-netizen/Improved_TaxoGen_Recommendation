import os
import json
import pandas as pd


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RAW_DIR = os.path.join(_PROJECT_ROOT, "data", "raw")
OUT_DIR = os.path.join(_PROJECT_ROOT, "data", "processed")

REVIEW_FILE = "Amazon_Fashion.jsonl"

REVIEW_PATH = os.path.join(RAW_DIR, REVIEW_FILE)
PRODUCTS_PATH = os.path.join(OUT_DIR, "products.csv")
OUT_PATH = os.path.join(OUT_DIR, "interactions.csv")

MAX_INTERACTIONS = 800000


def read_json_lines(path):
    rows = []

    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            line = line.strip()

            if not line:
                continue

            try:
                rows.append(json.loads(line))
            except Exception as e:
                print(f"[WARN] Skip bad JSON line {i}: {e}")

    return pd.DataFrame(rows)


def clean_text(x):
    if x is None or pd.isna(x):
        return ""

    return str(x).replace("\n", " ").replace("\r", " ").strip()


def clean_vote(x):
    if x is None or pd.isna(x):
        return 0

    try:
        return int(str(x).replace(",", ""))
    except Exception:
        return 0


def get_first_existing_column(df, candidates, default_name):
    for col in candidates:
        if col in df.columns:
            return col

    df[default_name] = ""
    return default_name


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    if not os.path.exists(PRODUCTS_PATH):
        raise FileNotFoundError(
            f"products.csv not found. Run 01_build_products.py first: {PRODUCTS_PATH}"
        )

    print("[LOAD] Fashion products:", PRODUCTS_PATH)
    products = pd.read_csv(PRODUCTS_PATH)

    if "product_id" not in products.columns:
        raise ValueError("products.csv must contain product_id")

    valid_product_ids = set(products["product_id"].astype(str))

    print("[INFO] Valid fashion products:", len(valid_product_ids))

    print("[LOAD] Review file:", REVIEW_PATH)

    if not os.path.exists(REVIEW_PATH):
        raise FileNotFoundError(f"Review file not found: {REVIEW_PATH}")

    reviews = read_json_lines(REVIEW_PATH)

    print("[INFO] Raw review shape:", reviews.shape)
    print("[INFO] Columns:", list(reviews.columns))

    user_col = get_first_existing_column(
        reviews,
        ["user_id", "reviewerID", "reviewer_id"],
        "__user_id"
    )

    product_col = get_first_existing_column(
        reviews,
        ["parent_asin", "asin", "product_id"],
        "__product_id"
    )

    rating_col = get_first_existing_column(
        reviews,
        ["rating", "overall", "stars"],
        "__rating"
    )

    text_col = get_first_existing_column(
        reviews,
        ["text", "reviewText", "review_text"],
        "__review_text"
    )

    title_col = get_first_existing_column(
        reviews,
        ["title", "summary"],
        "__summary"
    )

    timestamp_col = get_first_existing_column(
        reviews,
        ["timestamp", "unixReviewTime", "unix_review_time"],
        "__timestamp"
    )

    verified_col = get_first_existing_column(
        reviews,
        ["verified_purchase", "verified"],
        "__verified"
    )

    vote_col = get_first_existing_column(
        reviews,
        ["helpful_vote", "vote"],
        "__vote"
    )

    interactions = pd.DataFrame()

    interactions["user_id"] = reviews[user_col].astype(str)
    interactions["product_id"] = reviews[product_col].astype(str)

    interactions["rating"] = pd.to_numeric(
        reviews[rating_col],
        errors="coerce"
    ).fillna(0)

    interactions["review_text"] = reviews[text_col].apply(clean_text)
    interactions["summary"] = reviews[title_col].apply(clean_text)

    interactions["timestamp"] = pd.to_numeric(
        reviews[timestamp_col],
        errors="coerce"
    ).fillna(0).astype(int)

    interactions["verified"] = (
        reviews[verified_col]
        .fillna(False)
        .astype(bool)
        .astype(int)
    )

    interactions["vote"] = reviews[vote_col].apply(clean_vote)

    interactions = interactions[
        [
            "user_id",
            "product_id",
            "rating",
            "review_text",
            "summary",
            "timestamp",
            "verified",
            "vote"
        ]
    ]

    before = len(interactions)

    interactions = interactions[
        (interactions["user_id"].str.len() > 0) &
        (interactions["product_id"].str.len() > 0) &
        (interactions["rating"] > 0)
    ]

    print("[FILTER] Removed invalid interactions:", before - len(interactions))

    before = len(interactions)

    interactions = interactions[
        interactions["product_id"].isin(valid_product_ids)
    ].copy()

    print("[FILTER] Kept fashion-product interactions:", len(interactions), "/", before)

    interactions = interactions.drop_duplicates(
        subset=["user_id", "product_id", "timestamp"]
    )

    interactions = interactions.sort_values(
        by=["verified", "vote", "rating", "timestamp"],
        ascending=[False, False, False, False]
    ).head(MAX_INTERACTIONS).reset_index(drop=True)

    interactions.to_csv(
        OUT_PATH,
        index=False,
        encoding="utf-8"
    )

    print("[DONE] Saved interactions to:", OUT_PATH)
    print("[INFO] Final interactions:", len(interactions))
    print("[INFO] Users:", interactions["user_id"].nunique())
    print("[INFO] Products:", interactions["product_id"].nunique())


if __name__ == "__main__":
    main()