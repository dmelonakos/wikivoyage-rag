import json
import os
import sys

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

CHUNK_SET = os.environ.get("CHUNK_SET", "fixed")
CHUNKS_PATH = f"data/processed/chunks_{CHUNK_SET}.jsonl"
VECTORS_PATH = f"data/processed/embeddings_{CHUNK_SET}.npy"
IDS_PATH = f"data/processed/embeddings_{CHUNK_SET}_ids.json"

MODEL = "gemini-embedding-001"

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

with open(CHUNKS_PATH, encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f]
vectors = np.load(VECTORS_PATH)
DIMS = vectors.shape[1]  # vector length, read from the file (768 for full size, 256 when shrunk)
with open(IDS_PATH, encoding="utf-8") as f:
    ids = json.load(f)

# Safety check: vectors must line up with chunks in the same order
assert len(ids) == len(chunks) == len(vectors)
assert all(c["chunk_id"] == i for c, i in zip(chunks, ids))


def embed_query(question):
    result = client.models.embed_content(
        model=MODEL,
        contents=[question],
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY", output_dimensionality=DIMS),
    )
    v = np.array(result.embeddings[0].values, dtype=np.float32)
    return v / np.linalg.norm(v)


def vector_search(question, k=5):
    """Return the k chunks most similar in meaning to the question."""
    q = embed_query(question)
    scores = vectors @ q
    top = np.argsort(-scores)[:k]
    return [(chunks[i], float(scores[i])) for i in top]


if __name__ == "__main__":
    question = " ".join(sys.argv[1:])
    print(f"Question: {question}")
    print()
    for rank, (chunk, score) in enumerate(vector_search(question), start=1):
        print(f"{rank}. [{score:.3f}] {chunk['chunk_id']}  ({chunk['country']})")
        print(f"   {chunk['text'][:250]}...")
        print()