import json
import re

import mwparserfromhell
from mwparserfromhell.nodes import Text

# Wikivoyage templates that hold venue listings (museums, restaurants, hotels...)
LISTING_TYPES = {"see", "do", "buy", "eat", "drink", "sleep", "go", "listing"}


def _param(template, name):
    """Get a template parameter as plain text, or '' if missing."""
    if template.has(name):
        return template.get(name).value.strip_code().strip()
    return ""


def listing_to_text(template):
    """Turn {{see|name=...|hours=...}} into one readable line."""
    name = _param(template, "name")
    parts = [f"- {name}." if name else "-"]
    for label, key in [("Address", "address"), ("Hours", "hours"), ("Price", "price")]:
        value = _param(template, key)
        if value:
            parts.append(f"{label}: {value}.")
    content = _param(template, "content")
    if content:
        parts.append(content)
    return " ".join(parts)


def clean_wikitext(wikitext):
    code = mwparserfromhell.parse(wikitext)

    # 1. Remove image and category links completely
    for link in code.filter_wikilinks():
        target = str(link.title).strip().lower()
        if target.startswith(("file:", "image:", "category:")):
            try:
                code.remove(link)
            except ValueError:
                pass

    # 2. Turn listing templates into readable text
    for template in code.filter_templates(recursive=False):
        if str(template.name).strip().lower() in LISTING_TYPES:
            code.replace(template, "\n" + listing_to_text(template) + "\n")

    # 3. Turn ==Heading== into ## Heading
    for heading in code.filter_headings(recursive=False):
        title = heading.title.strip_code().strip()
        code.replace(heading, Text("\n" + "#" * heading.level + " " + title + "\n"))

    # 4. Strip all remaining markup (other templates, bold, links -> plain text)
    text = code.strip_code(normalize=True, collapse=True)

    # 5. Tidy whitespace
    text = "\n".join(line.strip() for line in text.splitlines())
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


if __name__ == "__main__":
    # Test on two articles: a big city with districts, and a smaller city
    test_titles = ["Munich", "Bruges"]

    records = {}
    with open("data/processed/articles_raw.jsonl", encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            if record["title"] in test_titles:
                records[record["title"]] = record

    for title in test_titles:
        cleaned = clean_wikitext(records[title]["text"])
        lines = cleaned.splitlines()
        headings = [l for l in lines if l.startswith("#")]
        listings = [l for l in lines if l.startswith("- ")]

        print("=" * 60)
        print(title)
        print("=" * 60)
        print(f"Headings ({len(headings)}): " + " | ".join(headings))
        print()
        print(f"Listings found: {len(listings)}")
        for l in listings[:5]:
            print("   " + l[:200])
        print()