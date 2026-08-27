import os
import numpy as np
import pandas as pd


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESSED_DIR = os.path.join(_PROJECT_ROOT, "data", "processed")

PRODUCTS_PATH = os.path.join(PROCESSED_DIR, "products_embedded.csv")
NODES_PATH = os.path.join(PROCESSED_DIR, "taxonomy_nodes_embedded.csv")

PRODUCT_EMB_PATH = os.path.join(PROCESSED_DIR, "product_embeddings.npy")
NODE_EMB_PATH = os.path.join(PROCESSED_DIR, "taxonomy_node_embeddings.npy")

PRODUCT_IDS_PATH = os.path.join(PROCESSED_DIR, "product_ids.npy")
NODE_IDS_PATH = os.path.join(PROCESSED_DIR, "taxonomy_node_ids.npy")

OUT_PATH = os.path.join(PROCESSED_DIR, "product_taxonomy_mapping.csv")

TOP_K = 3
BATCH_SIZE = 2048


def l2_normalize(x):
    norm = np.linalg.norm(x, axis=1, keepdims=True)
    norm[norm == 0] = 1.0
    return x / norm


def main():
    if not os.path.exists(PRODUCTS_PATH):
        raise FileNotFoundError(
            f"products_embedded.csv not found: {PRODUCTS_PATH}"
        )

    if not os.path.exists(NODES_PATH):
        raise FileNotFoundError(
            f"taxonomy_nodes_embedded.csv not found: {NODES_PATH}"
        )

    products = pd.read_csv(PRODUCTS_PATH)
    nodes = pd.read_csv(NODES_PATH)

    if "display_name" not in nodes.columns:
        nodes["display_name"] = nodes["name"].astype(str).str.replace("_", " ", regex=False)

    product_emb = np.load(PRODUCT_EMB_PATH).astype("float32")
    node_emb = np.load(NODE_EMB_PATH).astype("float32")

    product_emb = l2_normalize(product_emb).astype("float32")
    node_emb = l2_normalize(node_emb).astype("float32")

    product_ids = np.load(PRODUCT_IDS_PATH, allow_pickle=True)
    node_ids = np.load(NODE_IDS_PATH, allow_pickle=True)

    print("[INFO] Products:", len(products))
    print("[INFO] Nodes:", len(nodes))
    print("[INFO] Product emb:", product_emb.shape)
    print("[INFO] Node emb:", node_emb.shape)

    if len(products) != product_emb.shape[0]:
        raise ValueError(
            "products_embedded.csv and product_embeddings.npy size mismatch"
        )

    if len(nodes) != node_emb.shape[0]:
        raise ValueError(
            "taxonomy_nodes_embedded.csv and taxonomy_node_embeddings.npy size mismatch"
        )

    if len(product_ids) != product_emb.shape[0]:
        raise ValueError(
            "product_ids.npy and product_embeddings.npy size mismatch"
        )

    if len(node_ids) != node_emb.shape[0]:
        raise ValueError(
            "taxonomy_node_ids.npy and taxonomy_node_embeddings.npy size mismatch"
        )

    rows = []

    for start in range(0, len(products), BATCH_SIZE):
        end = min(start + BATCH_SIZE, len(products))

        batch_emb = product_emb[start:end]

        scores = np.matmul(batch_emb, node_emb.T)

        top_idx = np.argsort(-scores, axis=1)[:, :TOP_K]

        for i in range(top_idx.shape[0]):
            product_index = start + i
            product_id = str(product_ids[product_index])

            product_title = products.iloc[product_index].get("title", "")
            product_brand = products.iloc[product_index].get("brand", "")

            for rank, node_index in enumerate(top_idx[i], start=1):
                node = nodes.iloc[node_index]

                rows.append({
                "product_id": product_id,
                "product_title": product_title,
                "product_brand": product_brand,
                "node_id": int(node["node_id"]),
                "node_path": node["path"],
                "node_name": node["name"],
                "node_display_name": node["display_name"],
                "node_level": int(node["level"]),
                "similarity": float(scores[i, node_index]),
                "rank_num": rank
            })

        print(f"[MAP] {end}/{len(products)} products")

    mapping = pd.DataFrame(rows)

    mapping.to_csv(
        OUT_PATH,
        index=False,
        encoding="utf-8"
    )

    print("[DONE] Saved:", OUT_PATH)
    print("[INFO] Rows:", len(mapping))


if __name__ == "__main__":
    main()