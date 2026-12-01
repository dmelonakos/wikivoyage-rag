import json
import re

IN_PATH = "data/processed/articles_clean.jsonl"
OUT_PATH = "data/processed/chunks_structured.jsonl"

MAX_WORDS = 350      # same size limit as the fixed chunker, for a fair comparison
LONG_OVERLAP = 40    # overlap used only when one paragraph is longer than MAX_WORDS


def split_sections(text):
    """Split an article into (heading, body) pairs at '## ' headings."""
    sections, heading, lines = [], "Introduction", []
    for line in text.splitlines():
        if line.startswith("## "):
            sections.append((heading, "\n".join(lines)))
            heading, lines = line[3:].strip(), []
        else:
            lines.append(line)
    sections.append((heading, "\n".join(lines)))
    return [(h, b) for h, b in sections if b.strip()]


def split_blocks(body):
    """Split a section into paragraphs/listings (separated by blank lines)."""
    return [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]


def chunk_article(article):
    chunks = []

    for section, body in split_sections(article["text"]):
        current, count = [], 0
        sub = None         # most recent ### subheading seen
        start_sub = None   # subheading at the start of the current chunk

        def emit(blocks, sub_name):
            header = " > ".join(p for p in [article["title"], section, sub_name] if p)
            chunks.append({"header": header, "section": section, "body": "\n\n".join(blocks)})

        for block in split_blocks(body):
            first_line = block.splitlines()[0]
            if first_line.startswith("#"):
                sub = first_line.lstrip("#").strip()

            n = len(block.split())

            # A single block that's too long: split it into overlapping windows
            if n > MAX_WORDS:
                if current:
                    emit(current, start_sub)
                    current, count = [], 0
                words = block.split()
                step = MAX_WORDS - LONG_OVERLAP
                for s in range(0, len(words), step):
                    emit([" ".join(words[s:s + MAX_WORDS])], sub)
                    if s + MAX_WORDS >= len(words):
                        break
                continue

            # Adding this block would make the chunk too big: close the current chunk first
            if current and count + n > MAX_WORDS:
                emit(current, start_sub)
                current, count = [], 0

            if not current:
                start_sub = sub
            current.append(block)
            count += n

        if current:
            emit(current, start_sub)

    return chunks


all_chunks = []
with open(IN_PATH, encoding="utf-8") as f:
    for line in f:
        article = json.loads(line)
        for i, c in enumerate(chunk_article(article)):
            all_chunks.append({
                "chunk_id": f"{article['title']}#s{i}",
                "title": article["title"],
                "country": article["country"],
                "section": c["section"],
                "text": c["header"] + "\n\n" + c["body"],
            })

with open(OUT_PATH, "w", encoding="utf-8") as out:
    for chunk in all_chunks:
        out.write(json.dumps(chunk, ensure_ascii=False) + "\n")

word_counts = [len(c["text"].split()) for c in all_chunks]
print(f"Total chunks:          {len(all_chunks):,}")
print(f"Average words:         {sum(word_counts) // len(word_counts)}")
print(f"Tiny chunks (<30 wds): {sum(1 for n in word_counts if n < 30):,}")
print(f"Saved to {OUT_PATH}")

# Check the q11 problem: does the 'metro line A' chunk now mention Matosinhos?
print()
print("=" * 60)
for c in all_chunks:
    if c["title"] == "Porto" and "blue metro line a" in c["text"].lower():
        print(c["chunk_id"])
        print("=" * 60)
        print(c["text"][:900])
        print()
        print("Mentions Matosinhos:", "matosinhos" in c["text"].lower())
        break