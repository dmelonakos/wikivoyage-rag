import json
import os
import sys

# Use the same chunk set as search (set with: set CHUNK_SET=structured)
CHUNK_SET = os.environ.get("CHUNK_SET", "fixed")
path = f"data/processed/chunks_{CHUNK_SET}.jsonl"

wanted = sys.argv[1:]  # chunk IDs typed after the script name

with open(path, encoding="utf-8") as f:
    for line in f:
        chunk = json.loads(line)
        if chunk["chunk_id"] in wanted:
            print("=" * 70)
            print(chunk["chunk_id"])
            print("=" * 70)
            print(chunk["text"])
            print()