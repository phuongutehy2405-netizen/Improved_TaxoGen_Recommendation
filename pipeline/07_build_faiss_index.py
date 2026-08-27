import os
import faiss
import numpy as np


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESSED_DIR = os.path.join(_PROJECT_ROOT, "data", "processed")

PRODUCT_EMB_PATH = os.path.join(
    PROCESSED_DIR,
    "product_embeddings.npy"
)

OUT_INDEX_PATH = os.path.join(
    PROCESSED_DIR,
    "faiss.index"
)


def main():
    if not os.path.exists(PRODUCT_EMB_PATH):
        raise FileNotFoundError(
            f"product_embeddings.npy not found: {PRODUCT_EMB_PATH}"
        )

    embeddings = np.load(PRODUCT_EMB_PATH)

    if len(embeddings.shape) != 2:
        raise ValueError("Embeddings must be 2D")

    embeddings = embeddings.astype("float32")

    if embeddings.shape[0] == 0:
        raise ValueError("No embeddings found")

    print("[INFO] Embedding shape:", embeddings.shape)

    # =====================================================
    # Normalize for cosine similarity
    # =====================================================

    faiss.normalize_L2(embeddings)

    dim = embeddings.shape[1]

    # =====================================================
    # Inner Product = cosine after normalization
    # =====================================================

    index = faiss.IndexFlatIP(dim)

    index.add(embeddings)

    faiss.write_index(index, OUT_INDEX_PATH)

    print("[DONE] Saved FAISS index:", OUT_INDEX_PATH)
    print("[INFO] Total vectors:", index.ntotal)
    print("[INFO] Dimension:", dim)


if __name__ == "__main__":
    main()