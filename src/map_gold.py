import csv
import json
import os
import re

QUESTIONS_PATH = "evals/questions.csv"
CHUNK_SET = os.environ.get("CHUNK_SET", "fixed")
CHUNKS_PATH = f"data/processed/chunks_{CHUNK_SET}.jsonl"
OUT_PATH = f"evals/gold_{CHUNK_SET}.json"


def norm(text):
    """Lowercase and collapse whitespace so small formatting differences don't matter."""
    return re.sub(r"\s+", " ", text).strip().lower()


with open(CHUNKS_PATH, encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f]
for c in chunks:
    c["norm"] = norm(c["text"])

with open(QUESTIONS_PATH, encoding="utf-8-sig") as f:
    questions = [row for row in csv.DictReader(f) if row.get("id", "").strip()]

gold = {}
problems = 0

for q in questions:
    qid = q["id"].strip()
    titles = [t.strip() for t in q["source_title"].split(";") if t.strip()]
    phrases = [p.strip() for p in (q.get("answer_phrase") or "").split(";") if p.strip()]

    groups = []  # one list of matching chunk IDs per phrase
    status = "OK"

    if q["type"].strip() == "none" or not phrases:
        status = "no answer expected" if q["type"].strip() == "none" else "MISSING PHRASE"
    else:
        for phrase in phrases:
            p = norm(phrase)
            in_source = [c["chunk_id"] for c in chunks if c["title"] in titles and p in c["norm"]]
            if in_source:
                groups.append(in_source)
            else:
                elsewhere = [c["chunk_id"] for c in chunks if p in c["norm"]]
                hint = f" (found instead in: {', '.join(elsewhere[:3])})" if elsewhere else ""
                status = f"NOT FOUND: '{phrase}'{hint}"
                groups.append([])

    if status != "OK" and status != "no answer expected":
        problems += 1

    gold[qid] = {
        "type": q["type"].strip(),
        "question": q["question"].strip(),
        "answer": q["answer"].strip(),
        "source_titles": titles,
        "gold_groups": groups,
    }

    shown = " | ".join(", ".join(g) if g else "-" for g in groups)
    print(f"{qid}  {q['type'].strip():<6} {status:<20} {shown}")

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(gold, f, ensure_ascii=False, indent=1)

print()
print(f"{len(questions)} questions, {problems} with problems")
print(f"Saved to {OUT_PATH}")