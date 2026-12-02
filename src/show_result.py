import glob
import json
import sys

# Find the newest answer-results file (file names start with the date, so the last one is newest)
path = sorted(glob.glob("evals/results/*_answers.json"))[-1]
with open(path, encoding="utf-8") as f:
    data = json.load(f)

wanted = sys.argv[1:]  # question IDs typed after the script name, e.g. q24 q25

print(f"From: {path}")
for r in data["per_question"]:
    if r["id"] in wanted:
        print()
        print("=" * 70)
        print(f"{r['id']}  ({r['type']})  verdict: {r['verdict']}")
        print("=" * 70)
        print(f"Question:  {r['question']}")
        print(f"Answer:    {r['answer']}")
        print(f"Found:     {r['found']}")
        print(f"Citations: {', '.join(r['citations']) or '-'}")
        print(f"Retrieved: {', '.join(r['retrieved'])}")
        print(f"Judge:     {r['reason']}")