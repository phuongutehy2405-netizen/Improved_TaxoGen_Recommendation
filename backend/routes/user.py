from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from backend.database import engine

router = APIRouter(prefix="/user", tags=["user"])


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


@router.post("/register")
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


@router.post("/login")
def login(req: LoginRequest):
    with engine.connect() as conn:
        user = conn.execute(
            text("""
                SELECT id, username
                FROM app_users
                WHERE username = :username
                AND password = :password
            """),
            {
                "username": req.username,
                "password": req.password
            }
        ).fetchone()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return {
        "user_id": user.id,
        "username": user.username
    }


@router.post("/feedback")
def save_feedback(req: FeedbackRequest):
    if req.rating < 1 or req.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be from 1 to 5")

    with engine.begin() as conn:
        user = conn.execute(
            text("SELECT id FROM app_users WHERE id = :user_id"),
            {"user_id": req.user_id}
        ).fetchone()

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        product = conn.execute(
            text("SELECT product_id FROM products WHERE product_id = :product_id"),
            {"product_id": req.product_id}
        ).fetchone()

        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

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


@router.get("/feedback/{user_id}")
def get_user_feedback(user_id: int):
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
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
            """),
            {"user_id": user_id}
        ).fetchall()

    return [
        dict(row._mapping)
        for row in rows
    ]