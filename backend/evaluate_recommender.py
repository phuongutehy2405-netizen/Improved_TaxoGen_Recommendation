import math
import time
from collections import defaultdict

import pandas as pd

from backend.database import fetch_all
from backend.services.recommendation_service import recommend_products


TOP_K_LIST = [5, 10]
MIN_INTERACTIONS = 2
CANDIDATE_K = 100


# =========================
# RECOMMEND BY USER HISTORY
# =========================

def recommend_for_user_history(train_items, top_k=5):
    scores = defaultdict(float)

    train_set = set(str(x) for x in train_items)

    for seed_item in train_items:
        try:
            recs = recommend_products(seed_item, top_k=CANDIDATE_K)
        except Exception:
            continue

        for r in recs:
            pid = str(r["product_id"])

            # không gợi ý lại sản phẩm user đã tương tác
            if pid in train_set:
                continue

            final_score = float(r.get("final_score", 0))

            # cộng điểm từ nhiều sản phẩm lịch sử
            scores[pid] += final_score

    ranked = sorted(
        scores.items(),
        key=lambda x: x[1],
        reverse=True
    )

    return [pid for pid, score in ranked[:top_k]]


# =========================
# LOAD INTERACTIONS
# =========================

rows = fetch_all("""
SELECT
    i.user_id,
    i.product_id,
    i.rating,
    i.timestamp
FROM interactions i
JOIN products p
    ON i.product_id = p.product_id
WHERE i.rating >= 4
ORDER BY i.user_id, i.timestamp
""")

df = pd.DataFrame(rows)

print("[INFO] Interactions:")
print(df.head())

if df.empty:
    raise ValueError("No interactions found. Check table interactions.")

df["user_id"] = df["user_id"].astype(str)
df["product_id"] = df["product_id"].astype(str)
df["timestamp"] = pd.to_numeric(
    df["timestamp"],
    errors="coerce"
).fillna(0)


# =========================
# GROUP BY USER
# =========================

user_groups = df.groupby("user_id")
max_k = max(TOP_K_LIST)

precision_scores = {k: [] for k in TOP_K_LIST}
recall_scores = {k: [] for k in TOP_K_LIST}
ndcg_scores = {k: [] for k in TOP_K_LIST}

skipped_users = 0
error_users = 0
hit_users = {k: 0 for k in TOP_K_LIST}

start = time.time()
processed = 0


# =========================
# EVALUATION
# =========================

for user_id, group in user_groups:

    # sắp xếp đúng theo thời gian
    group = group.sort_values("timestamp")

    interactions = group["product_id"].astype(str).tolist()

    # cần đủ lịch sử để train/test
    if len(interactions) < MIN_INTERACTIONS:
        skipped_users += 1
        continue

    # Leave-one-out
    test_item = interactions[-1]
    train_items = interactions[:-1]

    if len(train_items) == 0:
        skipped_users += 1
        continue

    try:
        # tính 1 lần ở max_k, rồi cắt cho từng K nhỏ hơn
        # (thứ hạng không đổi theo top_k, chỉ điểm cắt thay đổi)
        recommended_ids = recommend_for_user_history(
            train_items=train_items,
            top_k=max_k
        )
    except Exception:
        error_users += 1
        continue

    if len(recommended_ids) == 0:
        error_users += 1
        continue

    for k in TOP_K_LIST:
        topk_ids = recommended_ids[:k]
        hit = 1 if test_item in topk_ids else 0

        if hit:
            hit_users[k] += 1

        precision = hit / k
        recall = hit

        dcg = 0.0
        if hit:
            rank = topk_ids.index(test_item) + 1
            dcg = 1 / math.log2(rank + 1)

        precision_scores[k].append(precision)
        recall_scores[k].append(recall)
        ndcg_scores[k].append(dcg)

    processed += 1
    if processed % 500 == 0:
        elapsed = time.time() - start
        print(f"[PROGRESS] {processed} users evaluated ({elapsed:.1f}s, {elapsed/processed:.2f}s/user)")


# =========================
# FINAL RESULTS
# =========================

if len(precision_scores[max_k]) == 0:
    raise ValueError(
        "No users evaluated. Try lowering MIN_INTERACTIONS or check interactions table."
    )

print("\n====================")
print("HYBRID (current code: 0.50*Semantic + 0.20*Taxonomy + 0.30*CF) - EVALUATION RESULTS")
print("====================")

print(f"Candidate K per seed: {CANDIDATE_K}")
print(f"Min interactions/user: {MIN_INTERACTIONS}")
print(f"Users evaluated: {len(precision_scores[max_k])}")
print(f"Users skipped:   {skipped_users}")
print(f"Users error:     {error_users}")
print(f"Elapsed:         {time.time() - start:.1f}s")

for k in TOP_K_LIST:
    avg_precision = sum(precision_scores[k]) / len(precision_scores[k])
    avg_recall = sum(recall_scores[k]) / len(recall_scores[k])
    avg_ndcg = sum(ndcg_scores[k]) / len(ndcg_scores[k])

    print(f"\n--- Top-{k} ---")
    print(f"Users hit:      {hit_users[k]}")
    print(f"Precision@{k}: {avg_precision:.4f}  ({avg_precision*100:.2f}%)")
    print(f"Recall@{k}:    {avg_recall:.4f}  ({avg_recall*100:.2f}%)")
    print(f"NDCG@{k}:      {avg_ndcg:.4f}  ({avg_ndcg*100:.2f}%)")
