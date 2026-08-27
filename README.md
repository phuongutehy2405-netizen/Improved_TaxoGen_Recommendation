# Improved TaxoGen — Taxonomy-aware Hybrid Recommender

Hệ gợi ý sản phẩm thời trang (Amazon Fashion) kết hợp **taxonomy** sinh tự động từ mô hình TaxoGen cải tiến, **semantic embedding** (Sentence-BERT + FAISS) và **collaborative filtering**, phục vụ nghiên cứu cho paper *"An Improved TaxoGen with Sentence-BERT and Density-Based Clustering for Taxonomy-Guided Product Recommendation"* (ICTA 2026).

> 📖 Muốn cài đặt và chạy toàn bộ hệ thống từ đầu? Xem hướng dẫn chi tiết từng bước tại **[Huong_Dan.md](Huong_Dan.md)**.

---

## Tính năng chính

- Sinh cây taxonomy sản phẩm tự động từ metadata + review (SBERT + HDBSCAN, xem `paper/`)
- Gán mỗi sản phẩm vào top-3 node taxonomy gần nhất theo cosine similarity
- Tìm kiếm sản phẩm tương tự bằng FAISS trên embedding SBERT
- Hệ gợi ý lai (hybrid): Semantic + Taxonomy + Collaborative Filtering
- Web app: FastAPI backend + React (TypeScript, Vite) frontend
- Script đánh giá offline (leave-one-out): hybrid recommender và baseline Collaborative Filtering riêng biệt

## Kiến trúc tổng quan

```text
Amazon Fashion (raw) → pipeline xử lý dữ liệu → MySQL
                                                   ↓
                                    FastAPI backend (hybrid recommender)
                                                   ↓
                                    React + TypeScript + Vite frontend
```

## Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Backend | Python, FastAPI, Uvicorn, SQLAlchemy, PyMySQL |
| Database | MySQL |
| ML / Data | Pandas, NumPy, scikit-learn, Sentence-Transformers, FAISS |
| Frontend | React 19, TypeScript, Vite, axios |

## Cấu trúc thư mục

```text
├── backend/       # FastAPI app, recommendation + CF services, script đánh giá
├── frontend/      # React + TypeScript + Vite
├── pipeline/      # Xử lý dữ liệu: raw → products/interactions/taxonomy → embedding → FAISS
├── data/          # raw/, processed/, outputs/taxonomy/ (không commit — xem .gitignore)
├── paper/         # Bản thảo ICTA2026 + tài liệu bổ sung thực nghiệm
├── MySQL.sql      # Schema database
└── Huong_Dan.md   # Hướng dẫn chi tiết từng bước
```

## Bắt đầu nhanh

Yêu cầu: Python 3.10+, Node.js 18+, MySQL đang chạy.

```bash
pip install -r requirements.txt
# tạo database + chạy MySQL.sql, cấu hình backend/config.py (xem Huong_Dan.md mục 5-6)
# chạy pipeline (pipeline/01_*.py → 07_*.py), rồi:
python backend/import_to_mysql.py
uvicorn backend.main:app --reload      # http://127.0.0.1:8000/docs
cd frontend && npm install && npm run dev   # http://localhost:5173
```

Chi tiết đầy đủ từng bước, danh sách API, cách chạy đánh giá recommender, và các lỗi thường gặp: xem **[Huong_Dan.md](Huong_Dan.md)**.

## Công thức gợi ý

Backend đang dùng công thức hybrid (`backend/services/recommendation_service.py`):

```text
FinalScore = 0.50 × SemanticScore + 0.20 × TaxonomyScore + 0.30 × CFScore
```

Chi tiết từng thành phần, các biến thể công thức khác còn sót lại trong code (script test CLI, route không dùng), và kết quả benchmark hybrid vs. baseline Collaborative Filtering: xem [Huong_Dan.md mục 12–13](Huong_Dan.md#12-chạy-đánh-giá-recommender) và [paper/CF_baseline_additions.md](paper/CF_baseline_additions.md).

## Tài liệu liên quan

- [Huong_Dan.md](Huong_Dan.md) — hướng dẫn cài đặt và vận hành chi tiết từng bước
- [paper/](paper/) — bản thảo ICTA2026 và nội dung bổ sung thực nghiệm CF baseline
