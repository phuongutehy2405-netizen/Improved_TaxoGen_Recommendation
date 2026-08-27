import os
import faiss
import numpy as np
import pandas as pd

from fastapi import APIRouter, HTTPException
from sqlalchemy import text

from backend.database import engine
from backend.config import PROCESSED_DIR, TOP_K, SEARCH_K


router = APIRouter(prefix="/recommend", tags=["recommend"])


PRODUCTS_PATH = os.path.join(PROCESSED_DIR, "products_embedded.csv")
MAPPING_PATH = os.path.join(PROCESSED_DIR, "product_taxonomy_mapping.csv")
PRODUCT_EMB_PATH = os.path.join(PROCESSED_DIR, "product_embeddings.npy")
PRODUCT_IDS_PATH = os.path.join(PROCESSED_DIR, "product_ids.npy")
FAISS_PATH = os.path.join(PROCESSED_DIR, "faiss.index")


products = pd.read_csv(PRODUCTS_PATH)
mapping = pd.read_csv(MAPPING_PATH)
embeddings = np.load(PRODUCT_EMB_PATH).astype("float32")
product_ids = np.load(PRODUCT_IDS_PATH, allow_pickle=True)
index = faiss.read_index(FAISS_PATH)


# compatible with both rank and rank_num
RANK_COL = "rank"
if "rank" not in mapping.columns and "rank_num" in mapping.columns:
    RANK_COL = "rank_num"


def get_main_node(product_id):
    rows = mapping[
        (mapping["product_id"].astype(str) == str(product_id)) &
        (mapping[RANK_COL].astype(int) == 1)
    ]

    if len(rows) == 0:
        return None

    return rows.iloc[0]["node_path"]


def get_taxonomy_score(target_node, candidate_node):
    if target_node is None or candidate_node is None:
        return 0.0

    target_parts = str(target_node).split("/")
    candidate_parts = str(candidate_node).split("/")

    if target_node == candidate_node:
        return 1.0

    if len(target_parts) > 0 and len(candidate_parts) > 0:
        if target_parts[0] == candidate_parts[0]:
            return 0.5

    return 0.0


def recommend_by_product(product_id, top_k=10):
    product_id = str(product_id)
    product_ids_list = [str(x) for x in product_ids.tolist()]

    if product_id not in product_ids_list:
        raise HTTPException(
            status_code=404,
            detail=f"Product not found in embeddings: {product_id}"
        )

    product_idx = product_ids_list.index(product_id)

    query_vec = embeddings[product_idx].reshape(1, -1).astype("float32")
    faiss.normalize_L2(query_vec)

    scores, indices = index.search(query_vec, SEARCH_K)

    target_node = get_main_node(product_id)

    results = []

    for score, idx in zip(scores[0], indices[0]):
        if idx < 0:
            continue

        if idx == product_idx:
            continue

        candidate = products.iloc[idx]
        candidate_id = str(product_ids[idx])

        candidate_node = get_main_node(candidate_id)

        taxonomy_score = get_taxonomy_score(target_node, candidate_node)
        semantic_score = float(score)

        final_score = 0.90 * semantic_score + 0.10 * taxonomy_score

        results.append({
            "product_id": candidate_id,
            "title": candidate.get("title", ""),
            "brand": candidate.get("brand", ""),
            "price": candidate.get("price", ""),
            "image": candidate.get("image", ""),
            "average_rating": candidate.get("average_rating", 0),
            "rating_number": candidate.get("rating_number", 0),
            "taxonomy_node": candidate_node,
            "semantic_score": semantic_score,
            "taxonomy_score": taxonomy_score,
            "final_score": final_score
        })

    results = sorted(
        results,
        key=lambda x: x["final_score"],
        reverse=True
    )

    return results[:top_k]


@router.get("/product/{product_id}")
def recommend_for_product(product_id: str, top_k: int = TOP_K):
    return recommend_by_product(product_id, top_k)


@router.get("/user/{user_id}")
def recommend_for_user(user_id: int, top_k: int = TOP_K):
    with engine.connect() as conn:
        history = conn.execute(
            text("""
                SELECT product_id, rating
                FROM user_feedback
                WHERE user_id = :user_id
                ORDER BY rating DESC, created_at DESC
                LIMIT 1
            """),
            {"user_id": user_id}
        ).fetchone()

    if not history:
        raise HTTPException(
            status_code=404,
            detail="User has no feedback yet"
        )

    seed_product_id = history.product_id

    return {
        "user_id": user_id,
        "seed_product_id": seed_product_id,
        "seed_rating": history.rating,
        "recommendations": recommend_by_product(seed_product_id, top_k)
    }