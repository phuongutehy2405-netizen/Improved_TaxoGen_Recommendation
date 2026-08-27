# Hướng Dẫn Chi Tiết — Taxonomy-aware Hybrid Recommender System

Tài liệu này là **hướng dẫn vận hành từng bước** (cài đặt, chạy pipeline, chạy backend/frontend, đánh giá mô hình, xử lý lỗi) cho project `Improved_TaxoGen_Recommendation`. Muốn xem tổng quan ngắn gọn về project thì đọc [README.md](README.md).

> Tài liệu được rà soát và cập nhật lại toàn bộ đường dẫn/lệnh chạy cho đúng với trạng thái repo hiện tại (trước đó README cũ có nhiều đường dẫn từ máy/thư mục cũ không còn tồn tại — xem mục 16 để biết chi tiết các lỗi đã sửa).

---

## 0. Yêu cầu hệ thống

- Windows 10/11
- Python 3.10+ (project đã test với 3.10 và 3.12)
- Node.js 18+ (frontend dùng Vite — cần Node tương đối mới)
- MySQL Server (đã test với MySQL 8.x) đang chạy ở `localhost:3306`
- Khoảng 5–10 GB dung lượng trống (dữ liệu Amazon Fashion raw + processed khá nặng)

---

## 1. Cấu trúc thư mục thực tế của project

```text
Improved_TaxoGen_Recommendation-master/
│
├── backend/
│   ├── config.py                     # đường dẫn dữ liệu + thông tin kết nối MySQL
│   ├── database.py                   # SQLAlchemy engine, fetch_all/fetch_one
│   ├── main.py                       # FastAPI app — TOÀN BỘ route đang dùng nằm ở đây
│   ├── import_to_mysql.py            # import 4 file CSV đã xử lý vào MySQL
│   ├── evaluate_recommender.py       # đánh giá hybrid recommender (leave-one-out)
│   ├── evaluate_cf_baseline.py       # đánh giá baseline Collaborative Filtering (mới thêm)
│   ├── routes/                       # ⚠ KHÔNG được main.py sử dụng — xem mục 11
│   │   ├── recommend_user.py
│   │   └── user.py
│   └── services/
│       ├── collaborative_filtering.py   # CF item-based (co-occurrence)
│       └── recommendation_service.py    # hybrid Semantic + Taxonomy + CF
│
├── frontend/                          # React + TypeScript + Vite (KHÔNG phải CRA)
│   ├── src/
│   │   ├── api/recommender.ts        # gọi API backend (API_BASE = http://127.0.0.1:8000)
│   │   ├── components/
│   │   ├── pages/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── index.html
│   ├── package.json
│   └── tsconfig.json
│
├── pipeline/
│   ├── download_data.py               # tải + giải nén dữ liệu Amazon Fashion 2023
│   ├── 01_build_products.py
│   ├── 02_build_interactions.py
│   ├── 03_build_taxonomy_nodes.py
│   ├── 04_embed_products.py
│   ├── 05_embed_taxonomy_nodes.py
│   ├── 06_map_products_to_taxonomy.py
│   ├── 07_build_faiss_index.py
│   └── 08_test_recommendation.py      # script CLI để test nhanh, KHÔNG dùng bởi backend
│
├── data/
│   ├── raw/                # Amazon_Fashion.jsonl(.gz), meta_Amazon_Fashion.jsonl(.gz)
│   ├── processed/          # products.csv, interactions.csv, *_embedded.csv, *.npy, faiss.index, ...
│   └── outputs/taxonomy/taxonomy.txt   # taxonomy sinh ra từ mô hình TaxoGen cải tiến
│
├── paper/
│   ├── 11.06.26 ICTA2026_Improved-TaxoGen.docx
│   └── CF_baseline_additions.md       # nội dung soạn sẵn bổ sung baseline CF vào paper
│
├── import_data.py           # script phụ để import nhanh products+interactions — xem mục 16
├── MySQL.sql                # schema đầy đủ (products, interactions, taxonomy_nodes, ...)
├── requirements.txt
├── README.md
└── Huong_Dan.md             # chính là file này
```

Toàn bộ đường dẫn dữ liệu trong code (`backend/config.py`, các file `pipeline/*.py`, `backend/import_to_mysql.py`) giờ được **tính tự động theo vị trí file** (`_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`), không còn hard-code ổ đĩa/thư mục cụ thể nữa. Nhờ vậy, copy/clone project sang máy khác hoặc thư mục khác (kể cả đổi ổ đĩa) **không cần sửa gì** trong các file này — chỉ cần giữ nguyên cấu trúc thư mục con (`backend/`, `pipeline/`, `data/` cùng nằm trong 1 thư mục gốc) là mọi đường dẫn tự khớp.

---

## 2. Công nghệ sử dụng

**Backend**
- Python, FastAPI, Uvicorn
- SQLAlchemy, PyMySQL, cryptography
- MySQL

**Machine Learning / Data Processing**
- Pandas, NumPy, scikit-learn
- Sentence-Transformers (`all-MiniLM-L6-v2`, 384 chiều)
- FAISS (`faiss-cpu`)

**Frontend**
- React 19 + TypeScript
- Vite (dev server, build tool) — **không phải** Create React App
- axios, react-router-dom

---

## 3. Chuẩn bị dữ liệu đầu vào

### 3.1. Dữ liệu Amazon Fashion (raw)

```text
data\raw\Amazon_Fashion.jsonl
data\raw\meta_Amazon_Fashion.jsonl
```

Nếu chưa có, chạy script tải tự động (đã trỏ đúng thư mục hiện tại):

```bash
python pipeline\download_data.py
```

Script này tải và giải nén 2 file từ Amazon Reviews 2023 (McAuley Lab):
- `Amazon_Fashion.jsonl` — review và tương tác người dùng
- `meta_Amazon_Fashion.jsonl` — metadata sản phẩm

### 3.2. File taxonomy từ TaxoGen cải tiến

```text
data\outputs\taxonomy\taxonomy.txt
```

File này là kết quả sinh cây taxonomy từ mô hình TaxoGen cải tiến (phần nghiên cứu chính của paper, nằm ngoài phạm vi Huong_Dan.md này).

### 3.3. Thư mục dữ liệu sau xử lý

Sau khi chạy pipeline, dữ liệu được lưu vào:

```text
data\processed\
```

Gồm: `products.csv`, `interactions.csv`, `taxonomy_nodes.csv`, `products_embedded.csv`, `taxonomy_nodes_embedded.csv`, `product_taxonomy_mapping.csv`, `product_embeddings.npy`, `product_ids.npy`, `taxonomy_node_embeddings.npy`, `taxonomy_node_ids.npy`, `faiss.index`.

---

## 4. Cài thư viện Python

```bash
cd D:\Co_Phuong\Improved_TaxoGen_Recommendation-master
pip install -r requirements.txt
```

Nếu máy có nhiều phiên bản Python:

```bash
py -m pip install -r requirements.txt
```

`requirements.txt` hiện có: `fastapi`, `uvicorn`, `sqlalchemy`, `pymysql`, `cryptography`, `pandas`, `numpy`, `scikit-learn`, `sentence-transformers`, `faiss-cpu`.

*(Lưu ý: `evaluate_recommender.py`/`evaluate_cf_baseline.py` không cần thư viện gì thêm ngoài danh sách trên.)*

---

## 5. Tạo database MySQL

Mở MySQL Workbench hoặc terminal MySQL:

```sql
CREATE DATABASE amazon_fashion CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE amazon_fashion;
```

Sau đó chạy toàn bộ nội dung file `MySQL.sql` (ví dụ `mysql -u root -p amazon_fashion < MySQL.sql`, hoặc copy nội dung vào Workbench và Execute). File này tạo các bảng:

```text
products
interactions
taxonomy_nodes
product_taxonomy_mapping
app_users
user_feedback
```

---

## 6. Cấu hình kết nối MySQL

Thông tin kết nối MySQL giờ khai báo **duy nhất 1 nơi**: `backend/config.py`. `backend/import_to_mysql.py` và `import_data.py` không còn tự khai báo mật khẩu nữa — cả hai đều `import` (`DATABASE_URL` / `DB_CONFIG`) trực tiếp từ `backend/config.py`, nên sửa mật khẩu ở 1 chỗ là áp dụng cho toàn bộ project.

```python
# backend/config.py
MYSQL_USER = "root"
MYSQL_PASSWORD = "your_mysql_password"     # <-- chỉ cần sửa đúng dòng này
MYSQL_HOST = "localhost"
MYSQL_PORT = 3306
MYSQL_DB = "amazon_fashion"
```

> ⚠️ **Trạng thái hiện tại:** `MYSQL_PASSWORD` đang để giá trị placeholder, không phải mật khẩu thật — chủ đích để chuẩn bị đưa repo lên Git/GitHub mà không lộ credential. **Mọi thứ cần kết nối MySQL (import, backend, `evaluate_*.py`, `import_data.py`) sẽ báo lỗi Access denied cho tới khi bạn sửa dòng này.**

**Trước khi chạy bất kỳ phần nào cần MySQL**, sửa đúng 1 dòng trong `backend/config.py`:

```python
MYSQL_PASSWORD = "mật_khẩu_mysql_thật_của_bạn"
```

> **⚠️ Chỉ sửa local trên máy mình — đừng commit lại giá trị thật.** File này vẫn bị git theo dõi bình thường (không nằm trong `.gitignore`, vì bản thân file `.py` cần được chia sẻ), nên nếu sửa mật khẩu thật vào rồi lỡ `git add -A`/`git commit`, mật khẩu sẽ vào thẳng lịch sử git.
>
> Cách an toàn: sau khi sửa xong, đánh dấu để git bỏ qua thay đổi ở file này:
> ```bash
> git update-index --skip-worktree backend/config.py
> ```
> Từ giờ `git status`/`git add -A` sẽ không thấy file này thay đổi nữa dù nội dung thật sự khác — tránh commit nhầm mật khẩu thật. Khi cần commit thay đổi *khác* (không phải mật khẩu) trong file này, tạm gỡ bằng `git update-index --no-skip-worktree backend/config.py`, commit xong rồi bật lại `--skip-worktree`.
>
> Về lâu dài, chuyển hẳn sang biến môi trường (`.env` + `python-dotenv`, được `.gitignore`) vẫn chắc chắn hơn `--skip-worktree` — đáng cân nhắc nếu nhiều người cùng dùng chung repo. Với 1 người dùng cục bộ thì cách trên là đủ.

---

## 7. Chạy pipeline xử lý dữ liệu

```bash
cd D:\Co_Phuong\Improved_TaxoGen_Recommendation-master\pipeline
```

Chạy lần lượt (đường dẫn trong từng file đã trỏ đúng `data\raw` / `data\processed` / `data\outputs\taxonomy` của repo hiện tại, không cần sửa gì thêm trừ khi đổi vị trí project):

| # | Lệnh | Input | Output |
|---|---|---|---|
| 1 | `python 01_build_products.py` | `data\raw\meta_Amazon_Fashion.jsonl` | `data\processed\products.csv` |
| 2 | `python 02_build_interactions.py` | `data\raw\Amazon_Fashion.jsonl` + `products.csv` | `data\processed\interactions.csv` |
| 3 | `python 03_build_taxonomy_nodes.py` | `data\outputs\taxonomy\taxonomy.txt` | `data\processed\taxonomy_nodes.csv` |
| 4 | `python 04_embed_products.py` | `products.csv` + `interactions.csv` | `products_embedded.csv`, `product_embeddings.npy`, `product_ids.npy` |
| 5 | `python 05_embed_taxonomy_nodes.py` | `taxonomy_nodes.csv` | `taxonomy_nodes_embedded.csv`, `taxonomy_node_embeddings.npy`, `taxonomy_node_ids.npy` |
| 6 | `python 06_map_products_to_taxonomy.py` | các file embedding ở bước 4, 5 | `product_taxonomy_mapping.csv` (top-3 taxonomy node/sản phẩm) |
| 7 | `python 07_build_faiss_index.py` | `product_embeddings.npy` | `faiss.index` |
| 8 | `python 08_test_recommendation.py --seed <product_id>` | toàn bộ file ở trên + DB MySQL đã có dữ liệu | in ra danh sách gợi ý ra console (test nhanh, không ghi file) |

Ghi chú bước 1: script lọc sản phẩm "thời trang" bằng một danh sách từ khoá cứng (`STRICT_FASHION_KEEP` / `NON_FASHION_BLOCK`), và bước 4 giới hạn tối đa `MAX_PRODUCTS = 150000` sản phẩm, `MIN_RATING = 3.0` trở lên.

Bước 8 cần **chạy sau khi đã import dữ liệu vào MySQL** (mục 8) vì nó đọc bảng `interactions`/`user_feedback` để dựng CF. Vài `product_id` hợp lệ để thử:

```text
B09VC1M2HX   B0BXGTPWK8   B09M6X79V9   B09NZSLYVL   B08DQK47B2   B07XBQVVC2
```

Ví dụ:

```bash
python 08_test_recommendation.py --seed B09VC1M2HX
```

> Script này dùng bộ trọng số **riêng** (`--weights S T C`, mặc định `0.40 0.20 0.40` + `--cf-scale 100`) để dễ quan sát ảnh hưởng của CF khi test thủ công — đây **không phải** công thức mà backend thật sự dùng khi phục vụ API (xem mục 13).

---

## 8. Import dữ liệu vào MySQL

```bash
cd D:\Co_Phuong\Improved_TaxoGen_Recommendation-master
python backend\import_to_mysql.py
```

Import 4 file vào 4 bảng tương ứng (xoá sạch bảng trước khi import lại — `DELETE FROM <table>`):

```text
data\processed\products_embedded.csv         -> products
data\processed\interactions.csv              -> interactions
data\processed\taxonomy_nodes_embedded.csv   -> taxonomy_nodes
data\processed\product_taxonomy_mapping.csv  -> product_taxonomy_mapping
```

Kiểm tra lại trong MySQL:

```sql
SELECT COUNT(*) FROM products;
SELECT COUNT(*) FROM interactions;
SELECT COUNT(*) FROM taxonomy_nodes;
SELECT COUNT(*) FROM product_taxonomy_mapping;
```

Ở trạng thái hiện tại của repo, các số liệu tương ứng khoảng: 150.000 / 800.000 / 70 / 450.000 dòng.

---

## 9. Chạy backend FastAPI

```bash
cd D:\Co_Phuong\Improved_TaxoGen_Recommendation-master
uvicorn backend.main:app --reload
```

Backend chạy tại `http://127.0.0.1:8000`. Swagger UI: `http://127.0.0.1:8000/docs`.

Kiểm tra nhanh `GET http://127.0.0.1:8000/` phải trả về:

```json
{ "message": "Taxonomy Recommender API is running" }
```

---

## 10. Chạy frontend (React + TypeScript + Vite)

```bash
cd D:\Co_Phuong\Improved_TaxoGen_Recommendation-master\frontend
npm install
npm run dev
```

> Frontend dùng **Vite**, không phải Create React App — lệnh chạy là `npm run dev` (không phải `npm start`), và cổng mặc định của Vite là **5173** (không phải 3000). Terminal sẽ in ra URL chính xác sau khi chạy, ví dụ `http://localhost:5173`.

Backend phải đang chạy song song ở `http://127.0.0.1:8000` — địa chỉ này được hard-code trong [frontend/src/api/recommender.ts](frontend/src/api/recommender.ts) (`API_BASE`), nếu đổi cổng backend thì phải sửa cả ở đây.

---

## 11. API hiện có (đọc trực tiếp từ `backend/main.py`)

> ⚠ Hai file `backend/routes/recommend_user.py` và `backend/routes/user.py` **không** được `main.py` include (`main.py` tự định nghĩa toàn bộ route ngay trong file, không import từ `backend.routes`). Hai file này hiện là code chết (dead code) — logic trùng lặp, thậm chí dùng công thức taxonomy khác (`0.90*Semantic + 0.10*Taxonomy`). Danh sách dưới đây chỉ liệt kê route **thực sự đang chạy**.

| Method | Path | Mô tả |
|---|---|---|
| GET | `/` | health check |
| GET | `/products?limit=&offset=` | danh sách sản phẩm |
| GET | `/products/{product_id}` | chi tiết sản phẩm + top-3 taxonomy |
| GET | `/recommend/product/{product_id}?top_k=` | gợi ý theo 1 sản phẩm (hybrid) |
| POST | `/recommend/history` | gợi ý theo nhiều sản phẩm lịch sử (body: `product_ids`, `top_k`) |
| GET | `/recommend/user/{user_id}?top_k=` | gợi ý dựa trên feedback rating cao nhất/gần nhất của user |
| POST | `/user/register` | đăng ký (body: `username`, `password`) |
| POST | `/user/login` | đăng nhập |
| POST | `/user/feedback` | lưu feedback (body: `user_id`, `product_id`, `rating`, `comment`) |
| GET | `/user/feedback/{user_id}` | lịch sử feedback |
| GET | `/user/history/{user_id}` | lịch sử tương tác từ bảng `interactions` (theo `user_id` dạng chuỗi gốc Amazon) |
| GET | `/app-user/history/{user_id}` | lịch sử feedback từ bảng `user_feedback` (theo `user_id` nội bộ, số nguyên) |
| GET | `/taxonomy` | toàn bộ cây taxonomy |
| GET | `/taxonomy/{node_id}` | chi tiết 1 node + tối đa 50 sản phẩm thuộc node đó |

*(2 route cuối — `/user/history` và `/app-user/history` — chưa có trong README cũ, đã bổ sung ở đây cho khớp code thật.)*

---

## 12. Chạy đánh giá recommender

### 12.1. Đánh giá hybrid recommender (Semantic + Taxonomy + CF)

```bash
cd D:\Co_Phuong\Improved_TaxoGen_Recommendation-master
python -m backend.evaluate_recommender
```

Phương pháp **leave-one-out** cho mỗi user (≥2 tương tác rating≥4): sản phẩm tương tác cuối cùng (theo timestamp) làm test item, các sản phẩm trước đó làm lịch sử train, gợi ý Top-K rồi kiểm tra test item có nằm trong Top-K không. In ra Precision/Recall/NDCG cho cả Top-5 và Top-10.

> ⚠ **Cảnh báo thời gian chạy:** với dữ liệu hiện tại (~15.800 user hợp lệ), script này mất khoảng **3.5–4 giờ** để chạy xong, vì mỗi sản phẩm gốc (seed item) tốn khoảng 400 lượt truy vấn MySQL riêng lẻ (không batch). Nên chạy nền (`... > log.txt &` hoặc tương đương) thay vì chờ trực tiếp trong terminal.

### 12.2. Đánh giá baseline Collaborative Filtering (mới thêm)

```bash
python -m backend.evaluate_cf_baseline
```

Đánh giá **riêng thành phần CF** (không có Semantic/Taxonomy), dùng đúng công thức cosine trên co-occurrence user đã có trong `collaborative_filtering.py`, cùng protocol leave-one-out như trên. Script này tự dựng lại đồ thị co-occurrence chỉ từ tập train (loại bỏ interaction bị giữ lại làm test) để tránh rò rỉ dữ liệu — xem chi tiết trong `paper/CF_baseline_additions.md`. Thời gian chạy: khoảng **2–3 phút** (rẻ hơn nhiều so với 12.1 vì không phải gọi FAISS/DB cho từng candidate).

Kết quả đo được gần nhất (tham khảo — số liệu đầy đủ và cách diễn giải nằm trong `paper/CF_baseline_additions.md`):

| Method | Coverage | Recall@10 | NDCG@10 |
|---|---|---|---|
| CF-only | 20.6% user có gợi ý | 1.94% | 1.10% |
| Semantic+Taxonomy (+CF) hybrid | 100% | 7.55% | 5.85% |

---

## 13. Công thức gợi ý sản phẩm — **có nhiều bản khác nhau trong repo, cần phân biệt rõ**

### 13.1. Công thức đang chạy thật trong backend (dùng bởi mọi API `/recommend/*`)

Định nghĩa tại [backend/services/recommendation_service.py](backend/services/recommendation_service.py):

```text
FinalScore = 0.50 × SemanticScore + 0.20 × TaxonomyScore + 0.30 × CFScore
```

- **SemanticScore**: cosine similarity giữa 2 vector SBERT (qua FAISS).
- **TaxonomyScore**: độ dài đoạn path taxonomy chung / độ sâu lớn nhất, tính trên top-3 taxonomy node của mỗi sản phẩm.
- **CFScore**: `common_users(i, j) / sqrt(users_i × users_j)` — cosine trên tập user cùng tương tác 2 sản phẩm (định nghĩa tại `backend/services/collaborative_filtering.py`).

> **Phát hiện quan trọng (đã kiểm chứng bằng thực nghiệm):** trên bộ dữ liệu Amazon Fashion hiện tại, `CFScore > 0` chỉ xảy ra ở **0.0126%** số cặp (seed, candidate) được chấm điểm — vì FAISS giới hạn candidate trong nhóm gần nhau về ngữ nghĩa, còn CF cần 2 sản phẩm có chung người review rating≥4, và dữ liệu tương tác quá thưa (88% user chỉ có đúng 1 tương tác rating≥4) khiến 2 điều kiện gần như không bao giờ trùng nhau. Kết quả là thành phần CF (30%) trong công thức trên **hầu như không ảnh hưởng gì** đến thứ hạng gợi ý thực tế — xem `paper/CF_baseline_additions.md` để biết số liệu đầy đủ.

### 13.2. Công thức trong paper (mục 3.6, Eq. 2) — **khác với 13.1**

```text
FinalScore = 0.75 × SemanticScore + 0.25 × TaxonomyScore   (không có CF)
```

Đây là công thức được viết trong paper gốc; code đã được chỉnh sửa thêm CFScore (thành công thức 13.1) sau khi paper được viết, nhưng paper chưa cập nhật theo. Bản chạy thực nghiệm cho thấy 2 công thức cho **kết quả giống hệt nhau** trên bộ dữ liệu hiện tại (vì lý do nêu ở 13.1) — chi tiết đầy đủ trong `paper/CF_baseline_additions.md`.

### 13.3. Công thức trong `pipeline/08_test_recommendation.py` — script CLI test thủ công, không liên quan đến backend

```text
FinalScore = w_sem × SemanticScore + w_tax × TaxonomyScore + w_cf × (CFScore × cf_scale)
```

Mặc định `w_sem=0.40, w_tax=0.20, w_cf=0.40, cf_scale=100`, có thể đổi qua tham số `--weights` / `--cf-scale`. Script này build CF model trực tiếp từ DB mỗi lần chạy, độc lập với `collaborative_filtering.py`, chỉ dùng để test/demo tay, **không** được `main.py` hay các script `evaluate_*.py` sử dụng.

### 13.4. `backend/routes/recommend_user.py` (dead code — xem mục 11)

```text
FinalScore = 0.90 × SemanticScore + 0.10 × TaxonomyScore   (không có CF)
```

Không được include vào `main.py` nên không bao giờ chạy trong thực tế — liệt kê ở đây chỉ để tránh nhầm lẫn nếu đọc code.

---

## 14. Thứ tự chạy nhanh từ đầu đến cuối

```bash
# 1. Vào thư mục project
cd D:\Co_Phuong\Improved_TaxoGen_Recommendation-master

# 2. Cài thư viện Python
pip install -r requirements.txt

# 3. Tạo database (chạy MySQL.sql trong MySQL Workbench/CLI)

# 4. Tải dữ liệu raw nếu chưa có
python pipeline\download_data.py

# 5. Chạy pipeline
cd pipeline
python 01_build_products.py
python 02_build_interactions.py
python 03_build_taxonomy_nodes.py
python 04_embed_products.py
python 05_embed_taxonomy_nodes.py
python 06_map_products_to_taxonomy.py
python 07_build_faiss_index.py

# 6. Import dữ liệu vào MySQL
#    (nhớ sửa MYSQL_PASSWORD từ placeholder thành mật khẩu thật trước — xem mục 6)
cd ..
python backend\import_to_mysql.py

# 7. (Tuỳ chọn) test nhanh recommender qua CLI
python pipeline\08_test_recommendation.py --seed B09VC1M2HX

# 8. Chạy backend
uvicorn backend.main:app --reload

# 9. Mở terminal khác, chạy frontend
cd frontend
npm install
npm run dev

# 10. (Tuỳ chọn) đánh giá recommender
python -m backend.evaluate_cf_baseline        # ~2-3 phút
python -m backend.evaluate_recommender        # ~3.5-4 giờ, nên chạy nền
```

---

## 15. Lưu ý khi đưa code lên Git/GitHub

Đã chuẩn bị sẵn: `git init` đã chạy, và `.gitignore` ở thư mục gốc đã tồn tại với nội dung:

```gitignore
# Python
__pycache__/
*.pyc
*.pyo

# Raw & processed data (regenerate via pipeline/, far too large for git)
data/raw/
data/processed/

# Frontend
frontend/node_modules/
frontend/dist/
frontend/dist-ssr/

# Environment / local secrets
.env
.env.local

# OS
.DS_Store
Thumbs.db

# Editor
.vscode/
.idea/

# Claude Code local state
.claude/
```

Đã kiểm tra `git add -A --dry-run`: đúng 46 file sẽ được add, không có file nào trong `data/raw`/`data/processed` (3.9GB) lọt vào.

Nên đẩy lên: `backend/`, `frontend/` (trừ `node_modules`), `pipeline/`, `paper/` (nếu không ngại công khai bản thảo), `MySQL.sql`, `requirements.txt`, `README.md`, `Huong_Dan.md`, `.gitignore`.

**Đã xử lý trước khi push:** mật khẩu MySQL hard-code đã được gộp về đúng 1 nơi (`backend/config.py`) và thay bằng placeholder `"your_mysql_password"` — `backend/import_to_mysql.py`/`import_data.py` giờ chỉ import từ đây, không còn khai báo riêng. Xem mục 6 để biết cách khôi phục mật khẩu thật khi chạy local mà không lỡ commit ngược lại.

**Còn lại, bạn tự thực hiện khi sẵn sàng:**

```bash
git add -A
git commit -m "..."
git remote add origin <URL repo của bạn>
git push -u origin master
```

---

## 16. Lỗi thường gặp

### Không tìm thấy file dữ liệu raw / taxonomy.txt

Kiểm tra đúng các đường dẫn ở mục 3. Nếu vẫn lỗi, kiểm tra hằng số `RAW_DIR`/`TAXONOMY_DIR` ở đầu file pipeline tương ứng có trỏ đúng vào `data\raw` hoặc `data\outputs\taxonomy` của repo hiện tại không (có thể bị đổi nếu bạn move project sang ổ đĩa/thư mục khác).

### Lỗi kết nối MySQL (Access denied / Can't connect)

Nguyên nhân phổ biến nhất: `MYSQL_PASSWORD` trong `backend/config.py` vẫn đang là placeholder `"your_mysql_password"` chứ chưa được sửa thành mật khẩu thật — xem mục 6 (chỉ cần sửa đúng 1 file này, `backend/import_to_mysql.py`/`import_data.py` tự động dùng theo). Ngoài ra kiểm tra MySQL đang bật và database `amazon_fashion` đã tạo.

### Lỗi thiếu thư viện FAISS

```bash
pip install faiss-cpu
```

### Lỗi frontend không gọi được backend

Đảm bảo backend đang chạy tại `http://127.0.0.1:8000` và không bị đổi cổng; nếu đổi, sửa `API_BASE` trong `frontend/src/api/recommender.ts`.

### `evaluate_recommender.py` chạy rất lâu / tưởng bị treo

Đây là hành vi bình thường (xem mục 12.1) — mỗi seed item gọi khoảng 400 query MySQL riêng lẻ (không batch), với ~15.800 user thì tổng cộng mất 3.5–4 giờ. Script có in `[PROGRESS]` mỗi 500 user để xác nhận vẫn đang chạy.

### `import_data.py` — lưu ý phạm vi

`import_data.py` giờ import `DB_CONFIG` thẳng từ `backend/config.py` (đã gộp về 1 nơi — xem mục 6), không còn fallback riêng nữa. Script này chỉ import 2 bảng (`products`, `interactions`) — muốn import đủ 4 bảng thì dùng `backend/import_to_mysql.py` (mục 8).

### Các đường dẫn tuyệt đối cũ đã được sửa trong phiên làm việc gần nhất

Trước đây, `backend/config.py` và toàn bộ 8 file `pipeline/*.py` + `download_data.py` + `backend/import_to_mysql.py` trỏ tới các đường dẫn máy/thư mục cũ không còn tồn tại hoặc là bản sao cũ (`D:\DATN\...`, `D:\Co_Phuong\Code\Improved_TaxoGen_Recommendation-master\Improved_TaxoGen_Recommendation-master\...`). Sau đó các file này được sửa tạm để trỏ cứng vào `D:\Co_Phuong\Improved_TaxoGen_Recommendation-master\data\...`, và cuối cùng được chuyển hẳn sang **tính đường dẫn tự động theo vị trí file** (không còn absolute path nào nữa — xem mục 1). Nếu bạn vẫn thấy lỗi `FileNotFoundError` liên quan đến đường dẫn, khả năng cao là cấu trúc thư mục con (`backend/`, `pipeline/`, `data/`) đã bị xáo trộn so với gốc, chứ không còn là vấn đề "đổi ổ đĩa/đổi máy" nữa.

---

## 17. Tóm tắt hệ thống

```text
Amazon Fashion raw data
        ↓
Lọc sản phẩm thời trang (01)
        ↓
Tạo interactions từ review (02)
        ↓
Đọc taxonomy từ TaxoGen cải tiến (03)
        ↓
SBERT embedding cho sản phẩm và taxonomy (04, 05)
        ↓
Gán sản phẩm vào Top-3 taxonomy nodes (06)
        ↓
Xây FAISS index (07)
        ↓
Import dữ liệu vào MySQL (import_to_mysql.py)
        ↓
FastAPI backend cung cấp API (main.py)
        ↓
React + TypeScript + Vite frontend hiển thị sản phẩm và gợi ý
```

Mô hình gợi ý đang chạy thật (mục 13.1):

```text
Hybrid Recommendation
= 0.50 × Semantic Similarity
+ 0.20 × Taxonomy Similarity
+ 0.30 × Collaborative Filtering   (đóng góp thực tế ~0 trên dữ liệu hiện tại — xem mục 13.1)
```
