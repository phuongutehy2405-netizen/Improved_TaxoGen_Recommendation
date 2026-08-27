import os
import pandas as pd


_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TAXONOMY_DIR = os.path.join(_PROJECT_ROOT, "data", "outputs", "taxonomy")
OUT_DIR = os.path.join(_PROJECT_ROOT, "data", "processed")

TAXONOMY_PATH = os.path.join(TAXONOMY_DIR, "taxonomy.txt")
OUT_PATH = os.path.join(OUT_DIR, "taxonomy_nodes.csv")


def clean_text(x):
    if x is None:
        return ""

    return str(x).replace("\n", " ").replace("\r", " ").strip()


def pretty_name(name):
    name = clean_text(name)
    return name.replace("_", " ")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    if not os.path.exists(TAXONOMY_PATH):
        raise FileNotFoundError(f"Taxonomy file not found: {TAXONOMY_PATH}")

    rows = []

    print("[LOAD] taxonomy.txt:", TAXONOMY_PATH)

    with open(TAXONOMY_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()

            if not line:
                continue

            parts = line.split("\t")

            if len(parts) != 2:
                continue

            path = clean_text(parts[0])
            keywords_str = clean_text(parts[1])

            if not path:
                continue

            keywords = [
                clean_text(k)
                for k in keywords_str.split(",")
                if clean_text(k)
            ]

            if len(keywords) == 0:
                continue

            node_name = path.split("/")[-1]

            parent = ""
            if "/" in path:
                parent = "/".join(path.split("/")[:-1])

            level = path.count("/") + 1

            readable_path = path.replace("/", " ").replace("_", " ")
            readable_keywords = " ".join(
                k.replace("_", " ")
                for k in keywords
            )

            text = (
                pretty_name(node_name)
                + " "
                + readable_path
                + " "
                + readable_keywords
            )

            rows.append({
                "path": path,
                "name": node_name,
                "display_name": pretty_name(node_name),
                "parent": parent,
                "level": level,
                "keywords": ",".join(keywords),
                "text": clean_text(text),
                "num_keywords": len(keywords)
            })

    df = pd.DataFrame(rows)

    if len(df) == 0:
        raise ValueError("taxonomy_nodes.csv rỗng. Kiểm tra taxonomy.txt")

    df = df.drop_duplicates(subset=["path"]).reset_index(drop=True)
    df.insert(0, "node_id", range(len(df)))

    df.to_csv(OUT_PATH, index=False, encoding="utf-8")

    print("[DONE] Saved:", OUT_PATH)
    print("[INFO] Nodes:", len(df))
    print("[INFO] Max level:", df["level"].max())


if __name__ == "__main__":
    main()