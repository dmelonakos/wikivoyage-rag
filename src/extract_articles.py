import bz2
import json
import xml.etree.ElementTree as ET

dump_path = "data/raw/enwikivoyage.xml.bz2"
titles_path = "data/processed/western_europe_titles.json"
out_path = "data/processed/articles_raw.jsonl"

with open(titles_path, encoding="utf-8") as f:
    selected = json.load(f)  # title -> country

count = 0
total_chars = 0

with bz2.open(dump_path, "rb") as f, open(out_path, "w", encoding="utf-8") as out:
    for event, elem in ET.iterparse(f, events=("end",)):
        if elem.tag.rsplit("}", 1)[-1] != "page":
            continue

        if elem.findtext("{*}ns") == "0":
            title = elem.findtext("{*}title")
            if title in selected:
                text = elem.findtext("{*}revision/{*}text") or ""
                record = {"title": title, "country": selected[title], "text": text}
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                count += 1
                total_chars += len(text)

        elem.clear()

print(f"Articles saved:        {count:,}")
print(f"Average length:        {total_chars // max(count, 1):,} characters")
print(f"Saved to {out_path}")

# Show the start of one article so we can see what the raw text looks like
print()
print("=" * 60)
print("Preview of the 'Munich' article (first 1,500 characters):")
print("=" * 60)
with open(out_path, encoding="utf-8") as f:
    for line in f:
        record = json.loads(line)
        if record["title"] == "Munich":
            print(record["text"][:1500])
            break