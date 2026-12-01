import json
import os
import sys
from datetime import datetime

from search import vector_search

CHUNK_SET = os.environ.get("CHUNK_SET", "fixed")
GOLD_PATH = f"evals/gold_{CHUNK_SET}.json"
CONFIG_NAME = sys.argv[1] if len(sys.argv) > 1 else f"vector_{CHUNK_SET}"
MAX_K = 20

with open(GOLD_PATH, encoding="utf-8") as f:
    gold = json.load(f)

rows = []
print(f"Config: {CONFIG_NAME}")
print()
print("id    type    hit@5  ranks of correct chunks")

for qid, g in gold.items():
    if g["type"] == "none":
        continue  # no correct chunk to find

    results = vector_search(g["question"], k=MAX_K)
    ranked_ids = [chunk["chunk_id"] for chunk, _ in results]

    # Best rank for each answer group (one group per source article)
    group_ranks = []
    for group in g["gold_groups"]:
        ranks = [ranked_ids.index(cid) + 1 for cid in group if cid in ranked_ids]
        group_ranks.append(min(ranks) if ranks else None)

    found = [r for r in group_ranks if r is not None]
    first_rank = min(found) if found else None
    all_found_rank = None if None in group_ranks else max(group_ranks)

    rows.append({
        "id": qid,
        "type": g["type"],
        "group_ranks": group_ranks,
        "first_rank": first_rank,
        "all_found_rank": all_found_rank,
        "top5": ranked_ids[:5],
    })

    hit5 = "yes" if all_found_rank is not None and all_found_rank <= 5 else "NO"
    shown = ", ".join(str(r) if r else f">{MAX_K}" for r in group_ranks)
    print(f"{qid}   {g['type']:<6}  {hit5:<5}  {shown}")


def recall_at(k):
    hits = [r for r in rows if r["all_found_rank"] is not None and r["all_found_rank"] <= k]
    return len(hits) / len(rows)


mrr = sum(1 / r["first_rank"] for r in rows if r["first_rank"]) / len(rows)

summary = {
    "config": CONFIG_NAME,
    "questions": len(rows),
    "recall@1": recall_at(1),
    "recall@5": recall_at(5),
    "recall@10": recall_at(10),
    "recall@20": recall_at(20),
    "mrr": mrr,
}

print()
print(f"Questions scored: {len(rows)}")
for key in ["recall@1", "recall@5", "recall@10", "recall@20"]:
    print(f"{key:<10} {summary[key]:.0%}")
print(f"{'MRR':<10} {mrr:.3f}")

os.makedirs("evals/results", exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d_%H%M")
out_path = f"evals/results/{stamp}_{CONFIG_NAME}.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"summary": summary, "per_question": rows}, f, ensure_ascii=False, indent=1)
print()
print(f"Saved to {out_path}")