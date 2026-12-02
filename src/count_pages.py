import bz2 # allows us to read a zipped file
import xml.etree.ElementTree as ET # read XML (structured text format)

path = "data/raw/enwikivoyage.xml.bz2" #file location

total_pages = 0
articles = 0
redirects = 0
examples = []

with bz2.open(path, "rb") as f:
    for event, elem in ET.iterparse(f, events=("end",)):
        # Tags look like "{http://...}page", so keep only the part after "}"
        tag = elem.tag.rsplit("}", 1)[-1]
        if tag != "page":
            continue

        total_pages += 1
        namespace = elem.findtext("{*}ns")
        title = elem.findtext("{*}title")
        is_redirect = elem.find("{*}redirect") is not None

        if namespace == "0":
            if is_redirect:
                redirects += 1
            else:
                articles += 1
                if len(examples) < 10:
                    examples.append(title)

        # Free memory for this page before moving to the next one
        elem.clear()

        if total_pages % 20000 == 0:
            print(f"...{total_pages:,} pages scanned")

print()
print(f"Total pages:        {total_pages:,}")
print(f"Travel articles:    {articles:,}")
print(f"Redirects (skip):   {redirects:,}")
print()
print("First 10 article titles:")
for t in examples:
    print(" -", t)