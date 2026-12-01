import bz2
import json
import re
import xml.etree.ElementTree as ET

path = "data/raw/enwikivoyage.xml.bz2"
out_path = "data/processed/hierarchy.json"

# Finds {{IsPartOf|Parent}} (or the older {{IsIn|Parent}}) in an article
PARENT_RE = re.compile(r"\{\{\s*(?:IsPartOf|IsIn)\s*\|\s*([^}|]+)", re.IGNORECASE)


def normalize(title):
    """Make titles consistent: underscores to spaces, first letter capitalized."""
    title = title.replace("_", " ").strip()
    return title[:1].upper() + title[1:]


parents = {}    # article title -> parent title (or None)
redirects = {}  # alias title -> real title
no_parent = 0

with bz2.open(path, "rb") as f:
    for event, elem in ET.iterparse(f, events=("end",)):
        if elem.tag.rsplit("}", 1)[-1] != "page":
            continue

        if elem.findtext("{*}ns") == "0":
            title = elem.findtext("{*}title")
            redirect = elem.find("{*}redirect")

            if redirect is not None:
                redirects[title] = normalize(redirect.get("title", ""))
            else:
                text = elem.findtext("{*}revision/{*}text") or ""
                match = PARENT_RE.search(text)
                if match:
                    parents[title] = normalize(match.group(1))
                else:
                    parents[title] = None
                    no_parent += 1

        elem.clear()

with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"parents": parents, "redirects": redirects}, f, ensure_ascii=False)

print(f"Articles mapped:        {len(parents):,}")
print(f"Articles with no parent: {no_parent:,}")
print(f"Redirects saved:         {len(redirects):,}")
print(f"Saved to {out_path}")


def chain(title):
    """Walk up the parents from an article, e.g. Munich -> Bavaria -> Germany."""
    steps = [title]
    seen = {title}
    while True:
        parent = parents.get(steps[-1])
        if parent is None:
            break
        parent = redirects.get(parent, parent)
        if parent in seen:
            break
        steps.append(parent)
        seen.add(parent)
    return " -> ".join(steps)


print()
print("Example chains:")
for t in ["Munich", "Seville", "Edinburgh", "Bruges", "Florence"]:
    if t in parents:
        print(" ", chain(t))