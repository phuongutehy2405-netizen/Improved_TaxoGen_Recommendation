#!/usr/bin/env python3
"""
Hybrid Recommendation System: Content‑based + Taxonomy + Collaborative Filtering

Usage:
    python 08_test_recommendation.py [--seed PRODUCT_ID] [--cf-scale SCALE] [--weights S T C]

Example:
    python 08_test_recommendation.py --seed B09VC1M2HX --cf-scale 1.0
"""

import os
import sys
import argparse
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _PROJECT_ROOT)

import faiss
import numpy as np
import pandas as pd

from backend.database import fetch_all
from backend.services import collaborative_filtering as cf_module

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------
PROCESSED_DIR = os.path.join(_PROJECT_ROOT, "data", "processed")

PRODUCTS_PATH = os.path.join(PROCESSED_DIR, "products_embedded.csv")
MAPPING_PATH = os.path.join(PROCESSED_DIR, "product_taxonomy_mapping.csv")
PRODUCT_EMB_PATH = os.path.join(PROCESSED_DIR, "product_embeddings.npy")
PRODUCT_IDS_PATH = os.path.join(PROCESSED_DIR, "product_ids.npy")
FAISS_PATH = os.path.join(PROCESSED_DIR, "faiss.index")

TOP_K = 10
SEARCH_K = 1000

# Default weights (will be overridden by command line)
DEFAULT_SEMANTIC = 0.40
DEFAULT_TAXONOMY = 0.20
DEFAULT_CF = 0.40
DEFAULT_CF_SCALE = 100.0


# ----------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------
def get_main_node(mapping, product_id):
    rows = mapping[
        (mapping["product_id"].astype(str) == str(product_id)) &
        (mapping["rank_num"].astype(int) == 1)
    ]
    if len(rows) == 0:
        return None
    return rows.iloc[0]["node_path"]


def get_taxonomy_score(target_node, candidate_node):
    if target_node is None or candidate_node is None:
        return 0.0
    target_parts = str(target_node).split("/")
    candidate_parts = str(candidate_node).split("/")
    common = 0
    for a, b in zip(target_parts, candidate_parts):
        if a == b:
            common += 1
        else:
            break
    max_depth = max(len(target_parts), len(candidate_parts))
    if max_depth == 0:
        return 0.0
    return common / max_depth


# ----------------------------------------------------------------------
# Build CF from database
# ----------------------------------------------------------------------
def build_cf_from_database():
    rows = fetch_all("""
        SELECT user_id, product_id
        FROM interactions
        WHERE user_id IS NOT NULL AND product_id IS NOT NULL
    """)
    if rows:
        print("[CF] Using 'interactions' table.")
        return _build_cf_from_rows(rows)

    rows = fetch_all("""
        SELECT user_id, product_id
        FROM user_feedback
        WHERE user_id IS NOT NULL AND product_id IS NOT NULL
    """)
    if rows:
        print("[CF] Using 'user_feedback' table.")
        return _build_cf_from_rows(rows)

    print("[CF] No interaction data found. CF disabled.")
    return False


def _build_cf_from_rows(rows):
    user_items = {}
    item_users = {}
    for row in rows:
        uid = str(row["user_id"]).strip()
        pid = str(row["product_id"]).strip()
        if not uid or not pid:
            continue
        user_items.setdefault(uid, set()).add(pid)
    for uid, items in user_items.items():
        for pid in items:
            item_users.setdefault(pid, set()).add(uid)
    cf_module._user_items = user_items
    cf_module._item_users = item_users
    print(f"[CF] Built: users={len(user_items)}, items={len(item_users)}")
    return True


def get_product_user_count(product_id):
    return len(cf_module._item_users.get(str(product_id).strip(), set()))


# ----------------------------------------------------------------------
# Recommendation function
# ----------------------------------------------------------------------
def recommend(product_id, products, mapping, embeddings, product_ids, index,
              top_k=10, w_sem=0.4, w_tax=0.2, w_cf=0.4, cf_scale=100.0):
    product_id = str(product_id).strip()
    product_ids_list = [str(x).strip() for x in product_ids.tolist()]
    if product_id not in product_ids_list:
        raise ValueError(f"Product not found: {product_id}")

    product_idx = product_ids_list.index(product_id)

    query_vec = embeddings[product_idx].reshape(1, -1).astype("float32")
    faiss.normalize_L2(query_vec)
    scores, indices = index.search(query_vec, SEARCH_K)

    target_node = get_main_node(mapping, product_id)
    results = []
    cf_positive = []

    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx == product_idx:
            continue

        candidate = products.iloc[idx]
        candidate_id = str(product_ids[idx]).strip()
        candidate_node = get_main_node(mapping, candidate_id)

        semantic_score = float(score)
        taxonomy_score = get_taxonomy_score(target_node, candidate_node)
        raw_cf = cf_module.get_cf_score(product_id, candidate_id)
        scaled_cf = raw_cf * cf_scale

        if raw_cf > 0:
            cf_positive.append((candidate_id, raw_cf, scaled_cf, semantic_score, taxonomy_score))

        final_score = (
            w_sem * semantic_score +
            w_tax * taxonomy_score +
            w_cf * scaled_cf
        )

        results.append({
            "product_id": candidate_id,
            "title": candidate.get("title", ""),
            "brand": candidate.get("brand", ""),
            "price": candidate.get("price", ""),
            "image": candidate.get("image", ""),
            "average_rating": candidate.get("average_rating", 0),
            "rating_number": candidate.get("rating_number", 0),
            "semantic_score": semantic_score,
            "taxonomy_node": candidate_node,
            "taxonomy_score": taxonomy_score,
            "cf_score_raw": raw_cf,
            "cf_score_scaled": scaled_cf,
            "final_score": final_score
        })

    if cf_positive:
        print(f"\n[CF] Found {len(cf_positive)} candidates with CF > 0 (top 5 shown):")
        for pid, raw, scaled, sem, tax in sorted(cf_positive, key=lambda x: x[2], reverse=True)[:5]:
            print(f"   {pid}: raw_CF={raw:.6f} (scaled={scaled:.4f}), semantic={sem:.4f}, taxonomy={tax:.4f}")
    else:
        print("\n[CF] No candidates with CF > 0 found in search results.")

    results.sort(key=lambda x: x["final_score"], reverse=True)
    return results[:top_k]


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=str, help="Product ID to use as seed")
    parser.add_argument("--cf-scale", type=float, default=DEFAULT_CF_SCALE,
                        help="Scale factor for CF score (default: 100)")
    parser.add_argument("--weights", type=float, nargs=3,
                        default=[DEFAULT_SEMANTIC, DEFAULT_TAXONOMY, DEFAULT_CF],
                        help="Semantic, Taxonomy, CF weights (e.g., 0.4 0.2 0.4)")
    args = parser.parse_args()

    w_sem, w_tax, w_cf = args.weights
    cf_scale = args.cf_scale

    print("[LOAD] products")
    products = pd.read_csv(PRODUCTS_PATH)
    print("[LOAD] mapping")
    mapping = pd.read_csv(MAPPING_PATH)
    print("[LOAD] embeddings")
    embeddings = np.load(PRODUCT_EMB_PATH).astype("float32")
    print("[LOAD] product ids")
    product_ids = np.load(PRODUCT_IDS_PATH, allow_pickle=True)
    print("[LOAD] FAISS index")
    index = faiss.read_index(FAISS_PATH)

    if len(products) != embeddings.shape[0]:
        raise ValueError("Mismatch: products vs embeddings")
    if len(product_ids) != embeddings.shape[0]:
        raise ValueError("Mismatch: product_ids vs embeddings")

    # Build CF
    has_cf = build_cf_from_database()
    if not has_cf:
        print("[CF] No data. CF disabled.")
        w_cf = 0.0
        cf_scale = 1.0

    product_ids_str = [str(x).strip() for x in product_ids.tolist()]

    # Xác định seed
    if args.seed:
        test_product_id = args.seed.strip()
        if test_product_id not in product_ids_str:
            print(f"ERROR: Seed {test_product_id} not found in product list.")
            sys.exit(1)
        print(f"[Seed] Using specified product: {test_product_id}")
        # Hiển thị số user nếu có CF
        if has_cf:
            ucnt = get_product_user_count(test_product_id)
            print(f"[Seed] This product has {ucnt} users.")
    else:
        # Tự động chọn sản phẩm có nhiều user nhất
        if has_cf:
            best = max([pid for pid in product_ids_str if pid in cf_module._item_users],
                       key=lambda p: len(cf_module._item_users[p]), default=None)
            if best:
                test_product_id = best
                print(f"[Seed] Auto-selected product with most users: {test_product_id} ({len(cf_module._item_users[best])} users)")
            else:
                print("[Seed] No product with CF data. Using first product.")
                test_product_id = product_ids_str[0]
        else:
            test_product_id = product_ids_str[0]

    idx = product_ids_str.index(test_product_id)
    print("\n[TEST PRODUCT]")
    print("product_id:", test_product_id)
    print("title:", products.iloc[idx].get("title", ""))
    print("brand:", products.iloc[idx].get("brand", ""))
    print("taxonomy:", get_main_node(mapping, test_product_id))

    results = recommend(
        product_id=test_product_id,
        products=products,
        mapping=mapping,
        embeddings=embeddings,
        product_ids=product_ids,
        index=index,
        top_k=TOP_K,
        w_sem=w_sem,
        w_tax=w_tax,
        w_cf=w_cf,
        cf_scale=cf_scale
    )

    print("\n[RECOMMENDATIONS]")
    for i, item in enumerate(results, start=1):
        print("=" * 80)
        print("Rank:", i)
        print("Product ID:", item["product_id"])
        print("Title:", item["title"])
        print("Brand:", item["brand"])
        print("Price:", item["price"])
        print("Taxonomy Node:", item["taxonomy_node"])
        print("Semantic Score:", round(item["semantic_score"], 4))
        print("Taxonomy Score:", round(item["taxonomy_score"], 4))
        print("CF Score (raw):", round(item["cf_score_raw"], 6))
        print("CF Score (scaled):", round(item["cf_score_scaled"], 4))
        print("Final Score:", round(item["final_score"], 4))


if __name__ == "__main__":
    main()