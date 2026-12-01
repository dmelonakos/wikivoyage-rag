import bz2

path = "data/raw/enwikivoyage.xml.bz2"

with bz2.open(path, "rt", encoding="utf-8") as f:
    for i, line in enumerate(f):
        if i >= 80:
            break
        print(line.rstrip())