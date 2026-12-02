import sys

from google.genai import types
from pydantic import BaseModel

from search import client, vector_search

EXPAND_MODEL = "gemini-3.5-flash-lite"  # small, fast model: this step only writes search queries
RRF_K = 60  # standard constant for Reciprocal Rank Fusion
ORIGINAL_WEIGHT = 2.0  # the original question's vote counts double vs. each rewrite

EXPAND_PROMPT = """You help a search engine find passages in a travel guide (Wikivoyage, Western Europe).
Rewrite the traveler's question into 3 short search queries that together would find
everything needed for a complete answer.
- Cover different angles, including related places the guide might discuss
  (for example nearby airports, neighbouring towns, or the country-level article).
- Each query should be short (under 12 words) and specific.

Question: {question}"""


class Queries(BaseModel):
    queries: list[str]


def expand_query(question):
    """Ask the model for 3 alternative search queries."""
    response = client.models.generate_content(
        model=EXPAND_MODEL,
        contents=EXPAND_PROMPT.format(question=question),
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
            response_schema=Queries,
        ),
    )
    return [q.strip() for q in response.parsed.queries if q.strip()][:3]


def expanded_search(question, k=5, per_query_k=20, return_queries=False):
    """Search with the original question plus 3 rewrites, then merge with RRF."""
    queries = [question] + expand_query(question)

    scores = {}   # chunk_id -> combined RRF score
    chunks = {}   # chunk_id -> chunk
    for q in queries:
        weight = ORIGINAL_WEIGHT if q == question else 1.0
        for rank, (chunk, _) in enumerate(vector_search(q, k=per_query_k), start=1):
            cid = chunk["chunk_id"]
            scores[cid] = scores.get(cid, 0) + weight / (RRF_K + rank)
            chunks[cid] = chunk

    top_ids = sorted(scores, key=scores.get, reverse=True)[:k]
    results = [(chunks[cid], scores[cid]) for cid in top_ids]
    return (results, queries) if return_queries else results


if __name__ == "__main__":
    question = " ".join(sys.argv[1:])
    results, queries = expanded_search(question, return_queries=True)

    print("Searches run:")
    for q in queries:
        print("  -", q)
    print()
    print("Top 5 after merging:")
    for rank, (chunk, score) in enumerate(results, start=1):
        print(f"{rank}. [{score:.4f}] {chunk['chunk_id']}  ({chunk['country']})")