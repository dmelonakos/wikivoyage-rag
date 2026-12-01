import glob
import json
import os
import sys
import time

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

CHUNK_SET = sys.argv[1] if len(sys.argv) > 1 else "fixed"
CHUNKS_PATH = f"data/processed/chunks_{CHUNK_SET}.jsonl"
BATCH_DIR = f"data/processed/embeddings_{CHUNK_SET}_batches"
OUT_VECTORS = f"data/processed/embeddings_{CHUNK_SET}.npy"
OUT_IDS = f"data/processed/embeddings_{CHUNK_SET}_ids.json"

MODEL = "gemini-embedding-001"
DIMS = 768
BATCH_SIZE = 50

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

with open(CHUNKS_PATH, encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f]

os.makedirs(BATCH_DIR, exist_ok=True)
n_batches = (len(chunks) + BATCH_SIZE - 1) // BATCH_SIZE
print(f"{len(chunks):,} chunks -> {n_batches:,} batches of {BATCH_SIZE}")

start = time.time()
done_this_run = 0

for b in range(n_batches):
    out_file = os.path.join(BATCH_DIR, f"batch_{b:05d}.npy")
    if os.path.exists(out_file):
        continue  # already done in an earlier run

    texts = [c["text"] for c in chunks[b * BATCH_SIZE:(b + 1) * BATCH_SIZE]]

    # Try up to 5 times, waiting longer after each error
    for attempt in range(5):
        try:
            result = client.models.embed_content(
                model=MODEL,
                contents=texts,
                config=types.EmbedContentConfig(
                    task_type="RETRIEVAL_DOCUMENT", output_dimensionality=DIMS
                ),
            )
            break
        except errors.APIError as e:
            wait = 5 * 2 ** attempt
            print(f"  batch {b}: error {e.code}, waiting {wait}s and retrying")
            time.sleep(wait)
    else:
        raise SystemExit("Too many errors in a row. Run the script again later; it will resume.")

    vectors = np.array([e.values for e in result.embeddings], dtype=np.float32)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    np.save(out_file, vectors)

    done_this_run += 1
    if done_this_run % 25 == 0:
        elapsed = time.time() - start
        print(f"...batch {b + 1:,}/{n_batches:,} done ({elapsed / 60:.1f} min elapsed)")

# Combine all batch files into one array, in order
batch_files = sorted(glob.glob(os.path.join(BATCH_DIR, "batch_*.npy")))
all_vectors = np.concatenate([np.load(f) for f in batch_files])

if len(all_vectors) != len(chunks):
    raise SystemExit(f"Mismatch: {len(all_vectors)} vectors vs {len(chunks)} chunks. Rerun the script.")

np.save(OUT_VECTORS, all_vectors)
with open(OUT_IDS, "w", encoding="utf-8") as f:
    json.dump([c["chunk_id"] for c in chunks], f, ensure_ascii=False)

print()
print(f"Done: {all_vectors.shape[0]:,} vectors of length {all_vectors.shape[1]}")
print(f"Total time this run: {(time.time() - start) / 60:.1f} min")
print(f"Saved to {OUT_VECTORS}")