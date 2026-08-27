from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.database import fetch_one, fetch_all, engine
from backend.services.recommendation_service import recommend_products

from sqlalchemy import text


app = FastAPI(title="Amazon Fashion Taxonomy Recommender")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================
# SCHEMAS
# =========================

class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class FeedbackRequest(BaseModel):
    user_id: int
    product_id: str
    rating: float
    comment: str = ""


class HistoryRecommendRequest(BaseModel):
    product_ids: list[str]
    top_k: int = 10


# =========================
# ROOT
# =========================

@app.get("/")
def root():
    return {"message": "Taxonomy Recommender API is running"}


# =========================
# USER API
# =========================

@app.post("/user/register")
def register(req: RegisterRequest):
    with engine.begin() as conn:
        existed = conn.execute(
            text("SELECT id FROM app_users WHERE username = :username"),
            {"username": req.username}
        ).fetchone()

        if existed:
            raise HTTPException(status_code=400, detail="Username already exists")

        conn.execute(
            text("""
                INSERT INTO app_users (username, password)
                VALUES (:username, :password)
            """),
            {
                "username": req.username,
                "password": req.password
            }
        )

    return {"message": "Register successfully"}


@app.post("/user/login")
def login(req: LoginRequest):
    user = fetch_one(
        """
        SELECT id, username
        FROM app_users
        WHERE username = :username AND password = :password
        """,
        {
            "username": req.username,
            "password": req.password
        }
    )

    if user is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return {
        "user_id": user["id"],
        "username": user["username"]
    }


@app.post("/user/feedback")
def save_feedback(req: FeedbackRequest):
    if req.rating < 1 or req.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be from 1 to 5")

    user = fetch_one(
        "SELECT id FROM app_users WHERE id = :user_id",
        {"user_id": req.user_id}
    )

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    product = fetch_one(
        "SELECT product_id FROM products WHERE product_id = :product_id",
        {"product_id": req.product_id}
    )

    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO user_feedback (user_id, product_id, rating, comment)
                VALUES (:user_id, :product_id, :rating, :comment)
                ON DUPLICATE KEY UPDATE
                    rating = VALUES(rating),
                    comment = VALUES(comment),
                    created_at = CURRENT_TIMESTAMP
            """),
            {
                "user_id": req.user_id,
                "product_id": req.product_id,
                "rating": req.rating,
                "comment": req.comment
            }
        )

    return {"message": "Feedback saved"}


@app.get("/user/feedback/{user_id}")
def get_user_feedback(user_id: int):
    return fetch_all(
        """
        SELECT
            uf.id,
            uf.user_id,
            uf.product_id,
            p.title,
            p.brand,
            p.image,
            uf.rating,
            uf.comment,
            uf.created_at
        FROM user_feedback uf
        JOIN products p ON uf.product_id = p.product_id
        WHERE uf.user_id = :user_id
        ORDER BY uf.created_at DESC
        """,
        {"user_id": user_id}
    )


# =========================
# PRODUCT API
# =========================

@app.get("/products")
def get_products(limit: int = 20, offset: int = 0):
    return fetch_all(
        """
        SELECT product_id, title, brand, price, image, average_rating, rating_number
        FROM products
        LIMIT :limit OFFSET :offset
        """,
        {"limit": limit, "offset": offset}
    )


@app.get("/products/{product_id}")
def get_product_detail(product_id: str):
    product = fetch_one(
        "SELECT * FROM products WHERE product_id = :product_id",
        {"product_id": product_id}
    )

    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    taxonomies = fetch_all(
        """
        SELECT *
        FROM product_taxonomy_mapping
        WHERE product_id = :product_id
        ORDER BY rank_num ASC
        LIMIT 3
        """,
        {"product_id": product_id}
    )

    product["taxonomies"] = taxonomies
    product["taxonomy"] = taxonomies[0] if taxonomies else None

    return product


# =========================
# RECOMMEND API
# =========================

@app.get("/recommend/product/{product_id}")
def recommend_by_product(product_id: str, top_k: int = 10):
    try:
        return recommend_products(product_id, top_k=top_k)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/recommend/history")
def recommend_by_history(req: HistoryRecommendRequest):
    if len(req.product_ids) == 0:
        raise HTTPException(
            status_code=400,
            detail="product_ids is empty"
        )

    history_products = []
    history_taxonomy = []
    score_map = {}

    history_set = set(str(pid).strip() for pid in req.product_ids if str(pid).strip())

    for product_id in history_set:
        product = fetch_one(
            """
            SELECT product_id, title, brand, price, image, average_rating, rating_number
            FROM products
            WHERE product_id = :product_id
            """,
            {"product_id": product_id}
        )

        if product is None:
            history_products.append({
                "product_id": product_id,
                "found": False
            })
            continue

        taxonomies = fetch_all(
            """
            SELECT 
                node_path,
                node_name,
                node_display_name,
                node_level,
                similarity,
                rank_num
            FROM product_taxonomy_mapping
            WHERE product_id = :product_id
            ORDER BY rank_num ASC
            LIMIT 3
            """,
            {"product_id": product_id}
        )

        history_products.append({
            **product,
            "found": True
        })

        history_taxonomy.append({
            "product_id": product_id,
            "title": product["title"],
            "brand": product["brand"],
            "taxonomies": taxonomies
        })

        try:
            recs = recommend_products(product_id, top_k=50)
        except ValueError:
            continue

        for rec in recs:
            rec_id = str(rec["product_id"])

            if rec_id in history_set:
                continue

            if rec_id not in score_map:
                score_map[rec_id] = rec
                score_map[rec_id]["aggregated_score"] = 0.0

            score_map[rec_id]["aggregated_score"] += float(
                rec.get("final_score", 0)
            )

    recommendations = sorted(
        score_map.values(),
        key=lambda x: x["aggregated_score"],
        reverse=True
    )[:req.top_k]

    return {
        "input_product_ids": list(history_set),
        "history_products": history_products,
        "history_taxonomy": history_taxonomy,
        "recommendations": recommendations
    }


@app.get("/recommend/user/{user_id}")
def recommend_for_user(user_id: int, top_k: int = 10):
    history = fetch_one(
        """
        SELECT product_id, rating
        FROM user_feedback
        WHERE user_id = :user_id
        ORDER BY rating DESC, created_at DESC
        LIMIT 1
        """,
        {"user_id": user_id}
    )

    if history is None:
        raise HTTPException(
            status_code=404,
            detail="User has no feedback yet"
        )

    seed_product_id = history["product_id"]

    try:
        recommendations = recommend_products(seed_product_id, top_k=top_k)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {
        "user_id": user_id,
        "seed_product_id": seed_product_id,
        "seed_rating": history["rating"],
        "recommendations": recommendations
    }


# =========================
# TAXONOMY API
# =========================

@app.get("/taxonomy")
def get_taxonomy():
    return fetch_all(
        """
        SELECT node_id, path, name, display_name, parent, level, keywords, num_keywords
        FROM taxonomy_nodes
        ORDER BY level, node_id
        """
    )


@app.get("/taxonomy/{node_id}")
def get_taxonomy_node(node_id: int):
    node = fetch_one(
        "SELECT * FROM taxonomy_nodes WHERE node_id = :node_id",
        {"node_id": node_id}
    )

    if node is None:
        raise HTTPException(status_code=404, detail="Taxonomy node not found")

    products = fetch_all(
        """
        SELECT p.product_id, p.title, p.brand, p.price, p.image, m.similarity
        FROM product_taxonomy_mapping m
        JOIN products p ON p.product_id = m.product_id
        WHERE m.node_id = :node_id AND m.rank_num = 1
        ORDER BY m.similarity DESC
        LIMIT 50
        """,
        {"node_id": node_id}
    )

    node["products"] = products
    return node
@app.get("/user/history/{user_id}")
def get_user_history(user_id: str):

    rows = fetch_all(
        """
        SELECT
            i.product_id,
            p.title,
            p.brand,
            i.rating,
            i.timestamp
        FROM interactions i
        JOIN products p
            ON p.product_id = i.product_id
        WHERE i.user_id = :user_id
        ORDER BY i.timestamp
        LIMIT 20
        """,
        {"user_id": user_id}
    )

    return rows
@app.get("/app-user/history/{user_id}")
def get_app_user_history(user_id: int):
    rows = fetch_all(
        """
        SELECT
            uf.product_id,
            p.title,
            p.brand,
            p.price,
            p.image,
            uf.rating,
            uf.comment,
            uf.created_at AS timestamp
        FROM user_feedback uf
        JOIN products p
            ON p.product_id = uf.product_id
        WHERE uf.user_id = :user_id
        ORDER BY uf.created_at
        LIMIT 20
        """,
        {"user_id": user_id}
    )

    return rows