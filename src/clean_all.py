import json

from clean_text import clean_wikitext

in_path = "data/processed/articles_raw.jsonl"
out_path = "data/processed/articles_clean.jsonl"

count = 0
failed = []
lengths = []

with open(in_path, encoding="utf-8") as f, open(out_path, "w", encoding="utf-8") as out:
    for line in f:
        record = json.loads(line)
        try:
            cleaned = clean_wikitext(record["text"])
        except Exception as e:
            failed.append((record["title"], str(e)[:80]))
            continue

        out.write(json.dumps({
            "title": record["title"],
            "country": record["country"],
            "text": cleaned,
        }, ensure_ascii=False) + "\n")

        count += 1
        lengths.append((len(cleaned), record["title"]))

        if count % 500 == 0:
            print(f"...{count:,} articles cleaned")

lengths.sort()
total = sum(n for n, _ in lengths)
short = [t for n, t in lengths if n < 500]

print()
print(f"Articles cleaned:   {count:,}")
print(f"Failed:             {len(failed)}")
print(f"Average length:     {total // max(count, 1):,} characters")
print(f"Very short (<500):  {len(short)}")
print()
print("5 shortest articles:")
for n, t in lengths[:5]:
    print(f"  {n:>6,}  {t}")
print("5 longest articles:")
for n, t in lengths[-5:]:
    print(f"  {n:>6,}  {t}")
if failed:
    print()
    print("Failures:")
    for t, err in failed[:10]:
        print(f"  {t}: {err}")
print()
print(f"Saved to {out_path}")