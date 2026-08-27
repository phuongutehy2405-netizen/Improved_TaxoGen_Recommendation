import os

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_DIR = os.path.join(_PROJECT_ROOT, "data")
PROCESSED_DIR = os.path.join(BASE_DIR, "processed")

MYSQL_USER = "root"
MYSQL_PASSWORD = "your_mysql_password"
MYSQL_HOST = "localhost"
MYSQL_PORT = 3306
MYSQL_DB = "amazon_fashion"

DATABASE_URL = (
    f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}"
    f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}?charset=utf8mb4"
)

# Dùng cho code gọi pymysql.connect(**DB_CONFIG) trực tiếp (vd. import_data.py)
DB_CONFIG = {
    "host": MYSQL_HOST,
    "user": MYSQL_USER,
    "password": MYSQL_PASSWORD,
    "database": MYSQL_DB,
    "charset": "utf8mb4",
}

PRODUCT_EMB_PATH = os.path.join(PROCESSED_DIR, "product_embeddings.npy")
PRODUCT_IDS_PATH = os.path.join(PROCESSED_DIR, "product_ids.npy")
FAISS_PATH = os.path.join(PROCESSED_DIR, "faiss.index")

TOP_K = 10
SEARCH_K = 200