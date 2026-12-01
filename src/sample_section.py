import argparse
import json
import random

parser = argparse.ArgumentParser()
parser.add_argument("title", nargs="*", help="Article title (optional)")
parser.add_argument("--section", "-s", help="Section heading, e.g. See, Eat, \"Get in\"")
args = parser.parse_args()

with open("data/processed/articles_clean.jsonl", encoding="utf-8") as f:
    articles = [json.loads(line) for line in f]

if args.title:
    wanted = " ".join(args.title).lower()
    articles = [a for a in articles if a["title"].lower() == wanted]
    if not articles:
        print("No article with that exact title.")
        raise SystemExit


def split_sections(text):
    """Split an article into its main (##) sections."""
    sections = []
    heading, lines = "Intro", []
    for line in text.splitlines():
        if line.startswith("## "):
            sections.append((heading, "\n".join(lines)))
            heading, lines = line[3:], []
        else:
            lines.append(line)
    sections.append((heading, "\n".join(lines)))
    return sections


candidates = []
for article in articles:
    for heading, body in split_sections(article["text"]):
        if len(body) < 300:
            continue
        if args.section and heading.lower() != args.section.lower():
            continue
        candidates.append((article, heading, body))

if not candidates:
    print("No matching sections found.")
    if args.title:
        names = [h for h, b in split_sections(articles[0]["text"]) if len(b) >= 300]
        print("Sections in this article:", " | ".join(names))
    raise SystemExit

article, heading, body = random.choice(candidates)
print("=" * 60)
print(f"ARTICLE: {article['title']}  |  COUNTRY: {article['country']}")
print(f"SECTION: {heading}")
print("=" * 60)
print(body[:1500])