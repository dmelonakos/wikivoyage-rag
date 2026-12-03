import glob
import gzip
import json
import os
import sys

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Which chunk set and which folder to read from (set with environment variables)
CHUNK_SET = os.environ.get("CHUNK_SET", "fixed")
DATA_DIR = os.environ.get("DATA_DIR", "data/processed")

CHUNKS_PATH = f"{DATA_DIR}/chunks_{CHUNK_SET}.jsonl"
VECTORS_PATH = f"{DATA_DIR}/embeddings_{CHUNK_SET}.npy"
IDS_PATH = f"{DATA_DIR}/embeddings_{CHUNK_SET}_ids.json"

MODEL = "gemini-embedding-001"

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def load_chunks():
    """Read chunks from a .jsonl file, or from a compressed .jsonl.gz if that's what exists."""
    if os.path.exists(CHUNKS_PATH):
        f = open(CHUNKS_PATH, encoding="utf-8")
    else:
        f = gzip.open(CHUNKS_PATH + ".gz", "rt", encoding="utf-8")
    with f:
        return [json.loads(line) for line in f]


def load_vectors():
    """Read vectors from one .npy file, or join several _partN.npy files back together."""
    if os.path.exists(VECTORS_PATH):
        return np.load(VECTORS_PATH)
    parts = sorted(glob.glob(f"{DATA_DIR}/embeddings_{CHUNK_SET}_part*.npy"))
    return np.concatenate([np.load(p) for p in parts])


chunks = load_chunks()
vectors = load_vectors()
DIMS = vectors.shape[1]  # vector length, read from the file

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