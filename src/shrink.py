import os
import shutil
import sys

import numpy as np

SOURCE = "structured"
DIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 256
TARGET = f"{SOURCE}{DIMS}"  # e.g. "structured256"

src = "data/processed"
vectors = np.load(f"{src}/embeddings_{SOURCE}.npy")

# Keep the first DIMS numbers of each vector (the most important ones, for Matryoshka models)
small = vectors[:, :DIMS].astype(np.float32)

# Re-scale each vector to length 1 so similarity scores stay comparable
small /= np.linalg.norm(small, axis=1, keepdims=True)

# Store at half precision: 2 bytes per number instead of 4
small = small.astype(np.float16)

np.save(f"{src}/embeddings_{TARGET}.npy", small)

# The new set uses the same chunks and IDs, just copied under the new name
shutil.copy(f"{src}/embeddings_{SOURCE}_ids.json", f"{src}/embeddings_{TARGET}_ids.json")
shutil.copy(f"{src}/chunks_{SOURCE}.jsonl", f"{src}/chunks_{TARGET}.jsonl")

before = os.path.getsize(f"{src}/embeddings_{SOURCE}.npy") / 1e6
after = os.path.getsize(f"{src}/embeddings_{TARGET}.npy") / 1e6
print(f"Vectors: {vectors.shape[1]} -> {DIMS} numbers each, float32 -> float16")
print(f"File size: {before:.0f} MB -> {after:.0f} MB ({before / after:.1f}x smaller)")
print(f"New chunk set: {TARGET}")