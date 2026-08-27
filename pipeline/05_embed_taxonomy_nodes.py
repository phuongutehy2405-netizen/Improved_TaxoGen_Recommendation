import os
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESSED_DIR = os.path.join(_PROJECT_ROOT, "data", "processed")

NODES_PATH = os.path.join(PROCESSED_DIR, "taxonomy_nodes.csv")

OUT_NODES_PATH = os.path.join(
    PROCESSED_DIR,
    "taxonomy_nodes_embedded.csv"
)

OUT_EMB_PATH = os.path.join(
    PROCESSED_DIR,
    "taxonomy_node_embeddings.npy"
)

OUT_IDS_PATH = os.path.join(
    PROCESSED_DIR,
    "taxonomy_node_ids.npy"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

BATCH_SIZE = 64
MIN_TEXT_LEN = 5


def clean_text(x):
    if x is None:
        return ""

    return str(x).replace("\n", " ").replace("\r", " ").strip()


def main():
    if not os.path.exists(NODES_PATH):
        raise FileNotFoundError(
            f"taxonomy_nodes.csv not found: {NODES_PATH}"
        )

    print("[LOAD] Taxonomy nodes:", NODES_PATH)

    nodes = pd.read_csv(NODES_PATH)

    if "node_id" not in nodes.columns:
        raise ValueError(
            "taxonomy_nodes.csv must contain column: node_id"
        )

    if "text" not in nodes.columns:
        raise ValueError(
            "taxonomy_nodes.csv must contain column: text"
        )

    if "display_name" not in nodes.columns:
        nodes["display_name"] = nodes.get("name", "")

    nodes["text"] = (
        nodes["text"]
        .fillna("")
        .astype(str)
        .apply(clean_text)
    )

    nodes["display_name"] = (
        nodes["display_name"]
        .fillna("")
        .astype(str)
        .apply(clean_text)
    )

    nodes["embedding_text"] = (
        nodes["display_name"].str.replace("_", " ", regex=False)
        + ". "
        + nodes["text"].str.replace("_", " ", regex=False)
    )

    nodes = nodes[
        nodes["embedding_text"].str.len() >= MIN_TEXT_LEN
    ].copy()

    nodes = nodes.drop_duplicates(
        subset=["path"]
    ).reset_index(drop=True)

    if len(nodes) == 0:
        raise ValueError("No taxonomy nodes to embed")

    node_ids = nodes["node_id"].values
    texts = nodes["embedding_text"].tolist()

    print("[INFO] Taxonomy nodes:", len(texts))
    print("[LOAD] SBERT model:", MODEL_NAME)

    model = SentenceTransformer(MODEL_NAME)

    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    embeddings = np.asarray(
        embeddings,
        dtype="float32"
    )

    nodes = nodes.drop(columns=["embedding_text"])

    nodes.to_csv(
        OUT_NODES_PATH,
        index=False,
        encoding="utf-8"
    )

    np.save(OUT_EMB_PATH, embeddings)
    np.save(OUT_IDS_PATH, node_ids)

    print("[DONE] Saved filtered nodes:", OUT_NODES_PATH)
    print("[DONE] Saved node embeddings:", OUT_EMB_PATH)
    print("[DONE] Saved node ids:", OUT_IDS_PATH)
    print("[INFO] Embedding shape:", embeddings.shape)


if __name__ == "__main__":
    main()