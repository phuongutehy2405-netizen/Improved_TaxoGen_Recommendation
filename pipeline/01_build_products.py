import os
import json
import re
import pandas as pd


# =========================================================
# PATH CONFIG
# =========================================================

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RAW_DIR = os.path.join(_PROJECT_ROOT, "data", "raw")
OUT_DIR = os.path.join(_PROJECT_ROOT, "data", "processed")

META_FILE = "meta_Amazon_Fashion.jsonl"

META_PATH = os.path.join(RAW_DIR, META_FILE)
OUT_PATH = os.path.join(OUT_DIR, "products.csv")


# =========================================================
# STRICT FASHION FILTER
# =========================================================

STRICT_FASHION_KEEP = {
    "dress", "dresses",
    "shirt", "shirts",
    "tshirt", "tee",
    "hoodie", "sweater",
    "jacket", "coat",
    "jean", "jeans",
    "pant", "pants",
    "legging", "leggings",
    "skirt", "shorts",

    "shoe", "shoes",
    "sneaker", "sneakers",
    "boot", "boots",
    "sandal", "sandals",
    "slipper", "slippers",
    "heel", "heels",

    "watch", "strap",
    "bag", "bags",
    "wallet", "handbag",
    "backpack", "purse",

    "jewelry", "jewellery",
    "necklace", "bracelet",
    "ring", "earring",

    "bikini", "swimsuit",
    "lingerie", "bra",

    "sock", "socks",
    "belt", "hat",
    "cap", "scarf",

    "cotton", "denim",
    "lace", "polyester",
    "spandex", "velvet",
    "leather", "wool",
    "chiffon", "satin",

    "fashion", "clothing",
    "apparel", "accessory",
}

NON_FASHION_BLOCK = {
    "book", "books",
    "paperback", "hardcover",
    "textbook",

    "physics", "java",
    "programming",
    "statistics",
    "economics",

    "calendar",
    "coffee",
    "cookbook",
    "recipe",

    "dvd", "music",
    "movie", "film",

    "manga", "comic",
    "anime", "novel",

    "toy", "lego",
    "game", "games",

    "electronics",
    "camera",
    "phone",
    "tablet",
}


# =========================================================
# READ JSONL
# =========================================================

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


# =========================================================
# CLEAN FUNCTIONS
# =========================================================

def clean_text(x):
    if x is None:
        return ""

    if isinstance(x, list):
        return " ".join(clean_text(v) for v in x)

    if isinstance(x, dict):
        return " ".join(clean_text(v) for v in x.values())

    if pd.isna(x):
        return ""

    text = str(x)

    text = text.replace("\n", " ")
    text = text.replace("\r", " ")

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def clean_price(x):
    if x is None or pd.isna(x):
        return ""

    return str(x).replace("$", "").strip()


def clean_image(x):
    if isinstance(x, list) and len(x) > 0:
        first = x[0]

        if isinstance(first, dict):
            for key in ["large", "hi_res", "thumb"]:
                if key in first and first[key]:
                    return str(first[key])

        return str(first)

    if isinstance(x, dict):
        for key in ["large", "hi_res", "thumb"]:
            if key in x and x[key]:
                return str(x[key])

    if isinstance(x, str):
        return x

    return ""


# =========================================================
# STRICT FASHION CHECK
# =========================================================

def is_fashion_product(text):
    text = clean_text(text).lower()

    words = set(re.findall(r"[a-zA-Z]+", text))

    if len(words & NON_FASHION_BLOCK) > 0:
        return False

    return len(words & STRICT_FASHION_KEEP) >= 1


# =========================================================
# MAIN
# =========================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    print("[LOAD] Metadata file:", META_PATH)

    if not os.path.exists(META_PATH):
        raise FileNotFoundError(
            f"Metadata file not found: {META_PATH}"
        )

    meta = read_json_lines(META_PATH)

    print("[INFO] Raw metadata shape:", meta.shape)

    required_cols = [
        "parent_asin",
        "title",
        "store",
        "features",
        "description",
        "categories",
        "main_category",
        "price",
        "images",
        "average_rating",
        "rating_number"
    ]

    for col in required_cols:
        if col not in meta.columns:
            meta[col] = ""

    products = meta[required_cols].copy()

    products = products.dropna(subset=["parent_asin"])

    products["parent_asin"] = (
        products["parent_asin"]
        .astype(str)
    )

    products = products.drop_duplicates(
        subset=["parent_asin"]
    )

    products["product_id"] = products["parent_asin"]

    products["title"] = (
        products["title"]
        .apply(clean_text)
    )

    products["brand"] = (
        products["store"]
        .apply(clean_text)
    )

    products["features"] = (
        products["features"]
        .apply(clean_text)
    )

    products["description"] = (
        products["description"]
        .apply(clean_text)
    )

    products["categories"] = (
        products["categories"]
        .apply(clean_text)
    )

    products["main_category"] = (
        products["main_category"]
        .apply(clean_text)
    )

    products["price"] = (
        products["price"]
        .apply(clean_price)
    )

    products["image"] = (
        products["images"]
        .apply(clean_image)
    )

    products["average_rating"] = pd.to_numeric(
        products["average_rating"],
        errors="coerce"
    ).fillna(0)

    products["rating_number"] = pd.to_numeric(
        products["rating_number"],
        errors="coerce"
    ).fillna(0).astype(int)

    products["text"] = (
        products["title"] + " " +
        products["brand"] + " " +
        products["features"] + " " +
        products["description"] + " " +
        products["categories"] + " " +
        products["main_category"]
    )

    products["text"] = (
        products["text"]
        .apply(clean_text)
    )

    # =====================================================
    # STRICT FASHION FILTER
    # =====================================================

    before = len(products)

    products = products[
        products["text"].apply(is_fashion_product)
    ].copy()

    print(
        "[FILTER] Fashion-only:",
        len(products),
        "/",
        before
    )

    # =====================================================
    # REMOVE LOW QUALITY
    # =====================================================

    before = len(products)

    products = products[
        (products["title"].str.len() >= 5) &
        (products["brand"].str.len() > 0) &
        (products["image"].str.len() > 0) &
        (products["text"].str.len() >= 20)
    ].copy()

    print(
        "[FILTER] Removed low-quality:",
        before - len(products)
    )

    # =====================================================
    # FINAL COLUMNS
    # =====================================================

    products = products[
        [
            "product_id",
            "title",
            "brand",
            "price",
            "image",
            "average_rating",
            "rating_number",
            "text"
        ]
    ]

    products = products.sort_values(
        by=["rating_number", "average_rating"],
        ascending=False
    ).reset_index(drop=True)

    products.to_csv(
        OUT_PATH,
        index=False,
        encoding="utf-8"
    )

    print("[DONE] Saved products to:", OUT_PATH)
    print("[INFO] Final products:", len(products))


if __name__ == "__main__":
    main()