import gzip
import os
import shutil

import numpy as np

SOURCE = "structured768"   # the 768-dim, float16 set we chose in Experiment 4
src = "data/processed"
out = "deploy_data"
os.makedirs(out, exist_ok=True)

# 1. Split the vectors into 2 files, each under GitHub's 50 MB warning size
vectors = np.load(f"{src}/embeddings_{SOURCE}.npy")
halves = np.array_split(vectors, 2)
for i, part in enumerate(halves):
    np.save(f"{out}/embeddings_deploy_part{i}.npy", part)

# 2. Compress the chunk text with gzip
with open(f"{src}/chunks_{SOURCE}.jsonl", "rb") as f_in:
    with gzip.open(f"{out}/chunks_deploy.jsonl.gz", "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)

# 3. Copy the chunk IDs (same order as the vectors)
shutil.copy(f"{src}/embeddings_{SOURCE}_ids.json", f"{out}/embeddings_deploy_ids.json")

print("Files in deploy_data:")
for name in sorted(os.listdir(out)):
    size = os.path.getsize(os.path.join(out, name)) / 1e6
    print(f"  {name:<34} {size:6.1f} MB")