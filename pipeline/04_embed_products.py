import os
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESSED_DIR = os.path.join(_PROJECT_ROOT, "data", "processed")

PRODUCTS_PATH = os.path.join(PROCESSED_DIR, "products.csv")
INTERACTIONS_PATH = os.path.join(PROCESSED_DIR, "interactions.csv")

OUT_PRODUCTS_PATH = os.path.join(PROCESSED_DIR, "products_embedded.csv")
OUT_EMB_PATH = os.path.join(PROCESSED_DIR, "product_embeddings.npy")
OUT_IDS_PATH = os.path.join(PROCESSED_DIR, "product_ids.npy")

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE = 128

MIN_TEXT_LEN = 20
MIN_TITLE_LEN = 5
MIN_RATING = 3.0
MAX_PRODUCTS = 150000

MAX_REVIEWS_PER_PRODUCT = 3
MAX_REVIEW_CHARS = 1200


def clean_str(x):
    if pd.isna(x):
        return ""
    return str(x).replace("\n", " ").replace("\r", " ").strip()


def build_review_texts():
    if not os.path.exists(INTERACTIONS_PATH):
        print("[WARN] interactions.csv not found. Skip review text.")
        return pd.DataFrame(columns=["product_id", "review_context"])

    print("[LOAD] Interactions:", INTERACTIONS_PATH)
    interactions = pd.read_csv(INTERACTIONS_PATH)

    required_cols = ["product_id", "rating", "review_text", "summary"]

    for col in required_cols:
        if col not in interactions.columns:
            interactions[col] = ""

    interactions["product_id"] = interactions["product_id"].astype(str)

    interactions["rating"] = pd.to_numeric(
        interactions["rating"],
        errors="coerce"
    ).fillna(0)

    interactions["review_text"] = interactions["review_text"].apply(clean_str)
    interactions["summary"] = interactions["summary"].apply(clean_str)

    # Chỉ lấy review tích cực để mô tả đặc điểm sản phẩm
    interactions = interactions[
        interactions["rating"] >= 4
    ].copy()

    interactions["review_full"] = (
        interactions["summary"] + ". " +
        interactions["review_text"]
    )

    interactions["review_full"] = interactions["review_full"].apply(clean_str)

    interactions = interactions[
        interactions["review_full"].str.len() > 10
    ].copy()

    if "vote" in interactions.columns:
        interactions["vote"] = pd.to_numeric(
            interactions["vote"],
            errors="coerce"
        ).fillna(0)
    else:
        interactions["vote"] = 0

    if "verified" in interactions.columns:
        interactions["verified"] = pd.to_numeric(
            interactions["verified"],
            errors="coerce"
        ).fillna(0)
    else:
        interactions["verified"] = 0

    interactions = interactions.sort_values(
        by=["verified", "vote", "rating"],
        ascending=[False, False, False]
    )

    review_rows = []

    for product_id, group in interactions.groupby("product_id"):
        reviews = (
            group["review_full"]
            .head(MAX_REVIEWS_PER_PRODUCT)
            .tolist()
        )

        review_context = " ".join(reviews)
        review_context = review_context[:MAX_REVIEW_CHARS]

        review_rows.append({
            "product_id": product_id,
            "review_context": review_context
        })

    review_df = pd.DataFrame(review_rows)

    print("[INFO] Products with review context:", len(review_df))

    return review_df


def main():
    if not os.path.exists(PRODUCTS_PATH):
        raise FileNotFoundError(f"products.csv not found: {PRODUCTS_PATH}")

    print("[LOAD] Products:", PRODUCTS_PATH)
    products = pd.read_csv(PRODUCTS_PATH)

    if "product_id" not in products.columns:
        raise ValueError("products.csv must contain column: product_id")

    if "text" not in products.columns:
        raise ValueError("products.csv must contain column: text")

    for col in ["title", "brand", "image", "text"]:
        if col not in products.columns:
            products[col] = ""

        products[col] = products[col].apply(clean_str)

    products["product_id"] = products["product_id"].astype(str)

    if "rating_number" not in products.columns:
        products["rating_number"] = 0

    if "average_rating" not in products.columns:
        products["average_rating"] = 0

    products["rating_number"] = pd.to_numeric(
        products["rating_number"],
        errors="coerce"
    ).fillna(0)

    products["average_rating"] = pd.to_numeric(
        products["average_rating"],
        errors="coerce"
    ).fillna(0)

    before = len(products)

    products = products[
        (products["text"].str.len() >= MIN_TEXT_LEN) &
        (products["title"].str.len() >= MIN_TITLE_LEN) &
        (products["brand"].str.len() > 0) &
        (products["brand"].str.lower() != "nan") &
        (products["image"].str.len() > 0) &
        (products["image"].str.lower() != "nan") &
        (products["average_rating"] >= MIN_RATING)
    ].copy()

    print("[FILTER] Removed low-quality products:", before - len(products))
    print("[FILTER] Remaining:", len(products))

    products = products.drop_duplicates(
        subset=["product_id"]
    ).reset_index(drop=True)

    products = products.sort_values(
        by=["rating_number", "average_rating"],
        ascending=False
    ).head(MAX_PRODUCTS).reset_index(drop=True)

    # =========================
    # ADD REVIEW CONTEXT
    # =========================

    review_df = build_review_texts()

    products = products.merge(
        review_df,
        on="product_id",
        how="left"
    )

    products["review_context"] = (
        products["review_context"]
        .fillna("")
        .apply(clean_str)
    )

    print(
        "[INFO] Products with non-empty review context:",
        (products["review_context"].str.len() > 0).sum()
    )

    # =========================
    # BUILD EMBEDDING TEXT
    # =========================

    products["embedding_text"] = (
        "Title: " + products["title"] + ". " +
        "Brand: " + products["brand"] + ". " +
        "Product information: " + products["text"] + ". " +
        "Customer reviews: " + products["review_context"]
    )

    product_ids = products["product_id"].astype(str).values
    texts = products["embedding_text"].tolist()

    print("[INFO] Products for embedding:", len(texts))

    if len(texts) == 0:
        raise ValueError("No products to embed. Check products.csv")

    print("[LOAD] SBERT model:", MODEL_NAME)
    model = SentenceTransformer(MODEL_NAME)

    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    embeddings = np.asarray(embeddings, dtype="float32")

    products = products.drop(columns=["embedding_text"])

    products.to_csv(
        OUT_PRODUCTS_PATH,
        index=False,
        encoding="utf-8"
    )

    np.save(OUT_EMB_PATH, embeddings)
    np.save(OUT_IDS_PATH, product_ids)

    print("[DONE] Saved selected products:", OUT_PRODUCTS_PATH)
    print("[DONE] Saved embeddings:", OUT_EMB_PATH)
    print("[DONE] Saved product ids:", OUT_IDS_PATH)
    print("[INFO] Embedding shape:", embeddings.shape)


if __name__ == "__main__":
    main()