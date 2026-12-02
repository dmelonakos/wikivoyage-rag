import json
import sys

title = sys.argv[1]
phrase = " ".join(sys.argv[2:]).lower()

with open("data/processed/articles_clean.jsonl", encoding="utf-8") as f:
    for line in f:
        article = json.loads(line)
        if article["title"].lower() == title.lower():
            matches = [l for l in article["text"].splitlines() if phrase in l.lower()]
            print(f"{len(matches)} matching lines in '{article['title']}'")
            for m in matches[:10]:
                # Show the text around the match, not just the start of the line
                i = m.lower().find(phrase)
                start = max(0, i - 100)
                prefix = "..." if start > 0 else ""
                print(" -", prefix + m[start:i + 250])
            break
    else:
        print("No article with that title.")