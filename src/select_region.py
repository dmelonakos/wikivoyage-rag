import json

hierarchy_path = "data/processed/hierarchy.json"
out_path = "data/processed/western_europe_titles.json"

COUNTRIES = [
    "United Kingdom", "Ireland",
    "Belgium", "Netherlands", "Luxembourg",
    "France", "Germany", "Switzerland", "Austria",
    "Spain", "Portugal", "Italy",
    "Monaco", "Liechtenstein", "Andorra", "San Marino",
]

with open(hierarchy_path, encoding="utf-8") as f:
    data = json.load(f)
parents = data["parents"]
redirects = data["redirects"]

# Warn if any country name doesn't match a Wikivoyage article title
for c in COUNTRIES:
    if c not in parents:
        print(f"WARNING: no article titled '{c}'")


def find_country(title):
    """Walk up the chain until we hit one of our countries (or run out)."""
    current = title
    seen = set()
    while current is not None and current not in seen:
        if current in COUNTRIES:
            return current
        seen.add(current)
        parent = parents.get(current)
        if parent is not None:
            parent = redirects.get(parent, parent)
        current = parent
    return None


selected = {}
for title in parents:
    country = find_country(title)
    if country is not None:
        selected[title] = country

counts = {}
for country in selected.values():
    counts[country] = counts.get(country, 0) + 1

print()
print("Articles per country:")
for country, n in sorted(counts.items(), key=lambda x: -x[1]):
    print(f"  {country:<16} {n:>6,}")
print(f"  {'TOTAL':<16} {len(selected):>6,}")

with open(out_path, "w", encoding="utf-8") as f:
    json.dump(selected, f, ensure_ascii=False, indent=1)
print()
print(f"Saved to {out_path}")