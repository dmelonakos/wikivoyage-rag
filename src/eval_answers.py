import json
import os
import sys
from datetime import datetime

from google.genai import types
from pydantic import BaseModel

from generate import ask
from search import client

CHUNK_SET = os.environ.get("CHUNK_SET", "fixed")
GOLD_PATH = f"evals/gold_{CHUNK_SET}.json"
CONFIG_NAME = sys.argv[1] if len(sys.argv) > 1 else f"vector_{CHUNK_SET}"
JUDGE_MODEL = "gemini-3.8-flash"

JUDGE_PROMPT = """You are grading a travel assistant's answer against a reference answer.

Question: {question}
Reference answer: {reference}
Assistant's answer: {answer}

Grading rules:
- "correct": contains the key facts of the reference answer and nothing that contradicts it.
  Extra details are fine if they don't contradict the reference.
- "partial": some key facts are right, but others are missing.
- "incorrect": wrong, contradicts the reference, or refuses to answer.

Give a verdict and a one-sentence reason."""


class Judgment(BaseModel):
    verdict: str
    reason: str


def judge(question, reference, answer):
    response = client.models.generate_content(
        model=JUDGE_MODEL,
        contents=JUDGE_PROMPT.format(question=question, reference=reference, answer=answer),
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
            response_schema=Judgment,
        ),
    )
    j = response.parsed
    verdict = j.verdict.strip().lower()
    if verdict not in {"correct", "partial", "incorrect"}:
        verdict = "incorrect"
    return verdict, j.reason


with open(GOLD_PATH, encoding="utf-8") as f:
    gold = json.load(f)

rows = []
print(f"Config: {CONFIG_NAME}")
print()

for qid, g in gold.items():
    r = ask(g["question"])

    if g["type"] == "none":
        verdict = "correct" if not r["found"] else "incorrect"
        reason = "Correctly declined" if not r["found"] else "Answered a question the guide can't answer"
    elif not r["found"]:
        verdict, reason = "incorrect", "Refused, but the answer is in the guide"
    else:
        verdict, reason = judge(g["question"], g["answer"], r["answer"])

    rows.append({"id": qid, "type": g["type"], "verdict": verdict, "reason": reason, **r})
    print(f"{qid}  {g['type']:<6} {verdict:<10} {reason}")

answerable = [r for r in rows if r["type"] != "none"]
unanswerable = [r for r in rows if r["type"] == "none"]
points = {"correct": 1.0, "partial": 0.5, "incorrect": 0.0}

summary = {
    "config": CONFIG_NAME,
    "answer_accuracy": sum(points[r["verdict"]] for r in answerable) / len(answerable),
    "fully_correct": sum(r["verdict"] == "correct" for r in answerable) / len(answerable),
    "wrongful_refusals": sum(not r["found"] for r in answerable),
    "refusal_accuracy": sum(r["verdict"] == "correct" for r in unanswerable) / max(len(unanswerable), 1),
    "invalid_citations": sum(len(r["invalid_citations"]) for r in rows),
    "avg_seconds": sum(r["search_seconds"] + r["llm_seconds"] for r in rows) / len(rows),
}

print()
print(f"Answer accuracy (partial = half): {summary['answer_accuracy']:.0%}")
print(f"Fully correct:                    {summary['fully_correct']:.0%}")
print(f"Wrongful refusals:                {summary['wrongful_refusals']}")
print(f"Refusal accuracy (none qs):       {summary['refusal_accuracy']:.0%}")
print(f"Invalid citations:                {summary['invalid_citations']}")
print(f"Average time per question:        {summary['avg_seconds']:.1f}s")

os.makedirs("evals/results", exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d_%H%M")
out_path = f"evals/results/{stamp}_{CONFIG_NAME}_answers.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"summary": summary, "per_question": rows}, f, ensure_ascii=False, indent=1)
print()
print(f"Saved to {out_path}")