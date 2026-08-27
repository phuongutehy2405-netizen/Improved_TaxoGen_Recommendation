import math
import time
from collections import defaultdict

import pandas as pd

from backend.database import fetch_all


TOP_K_LIST = [5, 10]
MIN_INTERACTIONS = 2


# =========================
# PURE ITEM-BASED CF RECOMMENDATION
# same co-occurrence score as backend.services.collaborative_filtering.get_cf_score
# (common_users / sqrt(users_i * users_j)), but ranks over all co-visited
# candidates instead of scoring a single pair.
# =========================

def cf_recommend_for_user_history(train_items, top_k, item_users, user_items):
    train_set = set(str(x) for x in train_items)
    scores = defaultdict(float)

    for seed_item in train_items:
        seed_item = str(seed_item)
        users_a = item_users.get(seed_item, set())

        if not users_a:
            continue

        na = len(users_a)

        candidates = set()
        for u in users_a:
            candidates |= user_items.get(u, set())
        candidates -= train_set
        candidates.discard(seed_item)

        for cand in candidates:
            users_b = item_users.get(cand, set())
            nb = len(users_b)

            if nb == 0:
                continue

            common = len(users_a & users_b)

            if common == 0:
                continue

            scores[cand] += common / math.sqrt(na * nb)

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    return [pid for pid, _ in ranked[:top_k]]


# =========================
# LOAD INTERACTIONS (same protocol as evaluate_recommender.py)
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
df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce").fillna(0)


# =========================
# LEAVE-ONE-OUT SPLIT (done BEFORE building the CF model)
#
# collaborative_filtering.build_item_cf() builds item_users/user_items from
# the full, unsplit interactions table. Reusing it here would leak each
# evaluated user's held-out test item back into their own co-occurrence
# neighborhood (the user themself links seed_item -> test_item), which
# guarantees a hit and massively inflates recall/NDCG. To get a valid
# offline number we build the co-occurrence graph from TRAIN interactions
# only, using the identical scoring formula as get_cf_score.
# =========================

user_groups = df.groupby("user_id")

eval_users = {}
item_users = defaultdict(set)
user_items = defaultdict(set)

skipped_users = 0

for user_id, group in user_groups:
    group = group.sort_values("timestamp")
    interactions = group["product_id"].astype(str).tolist()

    if len(interactions) < MIN_INTERACTIONS:
        skipped_users += 1
        train_items = interactions
    else:
        test_item = interactions[-1]
        train_items = interactions[:-1]
        eval_users[user_id] = (train_items, test_item)

    for pid in train_items:
        item_users[pid].add(user_id)
        user_items[user_id].add(pid)

print(f"[BUILD] item-based CF using co-occurrence (train-only, leak-free)")
print("[DONE] users:", len(user_items))
print("[DONE] items:", len(item_users))


# =========================
# EVALUATION (leave-one-out)
# =========================

max_k = max(TOP_K_LIST)

precision_scores = {k: [] for k in TOP_K_LIST}
recall_scores = {k: [] for k in TOP_K_LIST}
ndcg_scores = {k: [] for k in TOP_K_LIST}

error_users = 0
hit_users = {k: 0 for k in TOP_K_LIST}

start = time.time()
processed = 0

for user_id, (train_items, test_item) in eval_users.items():
    try:
        recommended_ids = cf_recommend_for_user_history(
            train_items=train_items,
            top_k=max_k,
            item_users=item_users,
            user_items=user_items,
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
    if processed % 2000 == 0:
        elapsed = time.time() - start
        print(f"[PROGRESS] {processed} users evaluated ({elapsed:.1f}s)")


# =========================
# FINAL RESULTS
# =========================

if len(precision_scores[max_k]) == 0:
    raise ValueError(
        "No users evaluated. Try lowering MIN_INTERACTIONS or check interactions table."
    )

print("\n====================")
print("CF BASELINE - EVALUATION RESULTS (train-only, leak-free)")
print("====================")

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
