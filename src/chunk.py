import json
import random

in_path = "data/processed/articles_clean.jsonl"
out_path = "data/processed/chunks_fixed.jsonl"

CHUNK_WORDS = 350    # about 500 tokens
OVERLAP_WORDS = 40   # words shared between neighboring chunks


def fixed_chunks(text, size, overlap):
    """Split text into pieces of `size` words, each overlapping the last by `overlap` words."""
    words = text.split()
    step = size - overlap
    chunks = []
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return chunks


all_chunks = []
with open(in_path, encoding="utf-8") as f:
    for line in f:
        article = json.loads(line)
        pieces = fixed_chunks(article["text"], CHUNK_WORDS, OVERLAP_WORDS)
        for i, piece in enumerate(pieces):
            all_chunks.append({
                "chunk_id": f"{article['title']}#c{i}",
                "title": article["title"],
                "country": article["country"],
                "text": piece,
            })

with open(out_path, "w", encoding="utf-8") as out:
    for chunk in all_chunks:
        out.write(json.dumps(chunk, ensure_ascii=False) + "\n")

word_counts = [len(c["text"].split()) for c in all_chunks]
print(f"Total chunks:       {len(all_chunks):,}")
print(f"Average words:      {sum(word_counts) // len(word_counts)}")
print(f"Saved to {out_path}")

# Show 3 random chunks so we can read what the search will actually see
random.seed(42)
for chunk in random.sample(all_chunks, 3):
    print()
    print("=" * 60)
    print(chunk["chunk_id"], "|", chunk["country"])
    print("=" * 60)
    print(chunk["text"][:500])