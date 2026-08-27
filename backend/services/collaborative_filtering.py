from collections import defaultdict
import math

from backend.database import fetch_all


_item_users = None
_user_items = None


def build_item_cf():
    global _item_users, _user_items

    print("[BUILD] item-based CF using co-occurrence")

    rows = fetch_all("""
        SELECT user_id, product_id
        FROM interactions
        WHERE user_id IS NOT NULL
          AND product_id IS NOT NULL
    """)

    _item_users = defaultdict(set)
    _user_items = defaultdict(set)

    for row in rows:
        user_id = str(row["user_id"])
        product_id = str(row["product_id"])

        _user_items[user_id].add(product_id)
        _item_users[product_id].add(user_id)

    print("[DONE] users:", len(_user_items))
    print("[DONE] items:", len(_item_users))


def get_cf_score(seed_product_id, candidate_product_id):
    global _item_users, _user_items

    seed_product_id = str(seed_product_id)
    candidate_product_id = str(candidate_product_id)

    if _item_users is None:
        build_item_cf()

    users_a = _item_users.get(seed_product_id, set())
    users_b = _item_users.get(candidate_product_id, set())

    if not users_a or not users_b:
        return 0.0

    common_users = len(users_a & users_b)

    if common_users == 0:
        return 0.0

    # cosine similarity dạng sparse
    score = common_users / math.sqrt(len(users_a) * len(users_b))

    return float(score)