import faiss
import numpy as np

from backend.config import (
    PRODUCT_EMB_PATH,
    PRODUCT_IDS_PATH,
    FAISS_PATH,
    TOP_K,
    SEARCH_K,
)

from backend.database import fetch_one, fetch_all
from backend.services.collaborative_filtering import get_cf_score


print("[LOAD] product embeddings")
product_embeddings = np.load(PRODUCT_EMB_PATH).astype("float32")

print("[LOAD] product ids")
product_ids = np.load(PRODUCT_IDS_PATH, allow_pickle=True)

print("[LOAD] faiss index")
faiss_index = faiss.read_index(FAISS_PATH)


product_id_to_index = {
    str(pid): idx
    for idx, pid in enumerate(product_ids)
}


def get_product(product_id):
    query = """
    SELECT *
    FROM products
    WHERE product_id = :product_id
    """

    return fetch_one(query, {"product_id": product_id})


def get_product_taxonomies(product_id):
    query = """
    SELECT *
    FROM product_taxonomy_mapping
    WHERE product_id = :product_id
    ORDER BY rank_num ASC
    LIMIT 3
    """

    return fetch_all(query, {"product_id": product_id})


def path_similarity(path_a, path_b):
    if path_a is None or path_b is None:
        return 0.0

    parts_a = str(path_a).split("/")
    parts_b = str(path_b).split("/")

    common = 0

    for a, b in zip(parts_a, parts_b):
        if a == b:
            common += 1
        else:
            break

    max_depth = max(len(parts_a), len(parts_b))

    if max_depth == 0:
        return 0.0

    return common / max_depth


def taxonomy_score(nodes_a, nodes_b):
    """
    Dùng Top-3 taxonomy nodes của mỗi sản phẩm.
    Điểm taxonomy = độ giống lớn nhất giữa mọi cặp node.
    """

    if not nodes_a or not nodes_b:
        return 0.0

    best_score = 0.0

    for node_a in nodes_a:
        for node_b in nodes_b:
            score = path_similarity(
                node_a.get("node_path"),
                node_b.get("node_path")
            )

            if score > best_score:
                best_score = score

    return best_score


def get_taxonomy_paths(nodes):
    if not nodes:
        return []

    return [
        node.get("node_path")
        for node in nodes
        if node.get("node_path") is not None
    ]


def recommend_products(product_id, top_k=TOP_K):
    product_id = str(product_id)

    if product_id not in product_id_to_index:
        raise ValueError(f"Product not found: {product_id}")

    query_index = product_id_to_index[product_id]

    query_vector = (
        product_embeddings[query_index]
        .reshape(1, -1)
        .astype("float32")
    )

    faiss.normalize_L2(query_vector)

    scores, indices = faiss_index.search(
        query_vector,
        SEARCH_K
    )

    source_taxonomies = get_product_taxonomies(product_id)

    recommendations = []

    for semantic_score, idx in zip(scores[0], indices[0]):

        if idx < 0:
            continue

        candidate_product_id = str(product_ids[idx])

        if candidate_product_id == product_id:
            continue

        candidate_product = get_product(candidate_product_id)

        if candidate_product is None:
            continue

        candidate_taxonomies = get_product_taxonomies(
            candidate_product_id
        )

        tax_score = taxonomy_score(
            source_taxonomies,
            candidate_taxonomies
        )

        cf_score = get_cf_score(
            product_id,
            candidate_product_id
        )

        final_score = (
            0.50 * float(semantic_score) +
            0.20 * float(tax_score) +
            0.30 * float(cf_score)
        )

        recommendations.append({
            "product_id": candidate_product["product_id"],
            "title": candidate_product.get("title"),
            "brand": candidate_product.get("brand"),
            "price": candidate_product.get("price"),
            "image": candidate_product.get("image"),
            "average_rating": candidate_product.get("average_rating"),
            "rating_number": candidate_product.get("rating_number"),

            "taxonomy_paths": get_taxonomy_paths(candidate_taxonomies),

            # giữ lại field cũ để frontend không lỗi
            "taxonomy_path": (
                candidate_taxonomies[0]["node_path"]
                if candidate_taxonomies
                else None
            ),

            "semantic_score": float(semantic_score),
            "taxonomy_score": float(tax_score),
            "cf_score": float(cf_score),
            "final_score": float(final_score),
        })

    recommendations = sorted(
        recommendations,
        key=lambda x: x["final_score"],
        reverse=True
    )

    return recommendations[:top_k]