# How this project works

A question-answering system for travelers. You ask a question about Western Europe in plain English, it finds the most relevant passages in Wikivoyage, and an AI model writes an answer that cites those passages. If the guide doesn't contain the answer, it says so instead of guessing.

The project is built as a pipeline: each script takes the previous script's output and turns it into something more useful.

```
Wikivoyage download -> explore -> filter to Western Europe -> clean -> split into chunks
   -> turn chunks into embeddings -> search -> AI writes cited answer -> score with test questions
```

---

## Stage 1: Explore the raw data

**`peek.py`**
Prints the first 80 lines of the Wikivoyage download so you can see what the raw file looks like.
- Tools: `bz2` (reads compressed files without unzipping them)

**`count_pages.py`**
Reads the whole download and counts real travel articles vs. redirects (alias pages like "NYC") and behind-the-scenes pages.
- Tools: `bz2`, `xml.etree` (reads XML one page at a time, so a 700 MB file never has to fit in memory)
- Result: about 35,000 travel articles out of 81,000 pages

---

## Stage 2: Narrow it down to Western Europe

**`build_hierarchy.py`**
Every Wikivoyage article says what it belongs to (Munich is part of Bavaria, Bavaria is part of Germany). This script records each article's parent so we can trace any place up to its country.
- Tools: `xml.etree`, `re` (regular expressions: pattern matching to find the `{{IsPartOf|...}}` tag)
- Output: `data/processed/hierarchy.json`

**`select_region.py`**
Walks each article up its chain of parents until it reaches a country, and keeps only the 16 Western European countries.
- Tools: plain Python, `json`
- Output: `data/processed/western_europe_titles.json` (5,242 articles)

**`extract_articles.py`**
Goes back through the download and saves the full text of just those 5,242 articles.
- Tools: `bz2`, `xml.etree`, `json`
- Output: `data/processed/articles_raw.jsonl` (one article per line)

---

## Stage 3: Clean the text

**`clean_text.py`**
The cleaning logic. Wikivoyage text is full of formatting codes (`{{templates}}`, `[[links]]`, `'''bold'''`). This removes them, with two deliberate exceptions:
- **Listings** (museums, restaurants, hotels) are rewritten as readable lines with name, address, hours and price, because a basic cleaner would delete them and they hold the most useful facts.
- **Headings** are kept as `## See`, `### By train` and so on, so chunks can follow the article's structure later.
- Tools: `mwparserfromhell` (understands wiki formatting so it can be cleaned properly)

**`clean_all.py`**
Runs the cleaner on all 5,242 articles.
- Output: `data/processed/articles_clean.jsonl`

---

## Stage 4: Split articles into chunks

Search works on small passages ("chunks"), not whole articles. A 200,000-character article would match almost any question.

**`chunk.py`** (baseline)
Cuts every article into pieces of about 350 words, overlapping by 40 words. Simple, but it can cut a fact away from its context.
- Output: `data/processed/chunks_fixed.jsonl` (26,338 chunks)

**`chunk_structured.py`** (current best)
Splits at section boundaries first, keeps whole paragraphs together, and starts each chunk with a label like `Porto > Eat` so every chunk says what place and topic it's about.
- Output: `data/processed/chunks_structured.jsonl` (58,738 chunks)

---

## Stage 5: Turn chunks into embeddings

An **embedding** is a list of numbers (768 of them here) that represents a passage's meaning. Passages with similar meaning get similar numbers, so a question can find a matching passage even if they share no words.

**`embed_test.py`**
A small demo: embeds one question and five sentences and ranks them by similarity.

**`embed_chunks.py`**
Embeds every chunk using Google's Gemini embedding model, 50 at a time. Saves progress as it goes and picks up where it left off if interrupted. Run with a chunk set name: `python src\embed_chunks.py structured`.
- Tools: `google-genai` (Google's API library), `numpy` (fast math on large lists of numbers), `python-dotenv` (loads the API key from a private `.env` file)
- Output: `data/processed/embeddings_<set>.npy`
- Cost: about $2 per full run on Gemini's paid tier

---

## Stage 6: Search and answer

**`search.py`**
Embeds the question, compares it with every chunk's embedding, and returns the closest matches. At this size, comparing against all 58,000 chunks takes under a second, so no separate database is needed.
- Tools: `google-genai`, `numpy`
- Try it: `python src\search.py How do I get to Zermatt?`

**`generate.py`**
The full system. Takes the top 5 chunks from search, sends them to Gemini with strict instructions (answer only from these sources, cite every claim, say so if the answer isn't there), then checks with code that every citation points to a chunk it was actually given.
- Tools: `google-genai` (model: `gemini-3.5-flash`), `pydantic` (forces the AI to reply in a fixed structure: answer, citations, found yes/no)
- Try it: `python src\generate.py Can I drive into Zermatt?`

---

## Stage 7: Measure quality

**`sample_section.py`** and **`find_in_article.py`**
Helpers for writing test questions. One shows a random (or chosen) section of an article; the other searches an article for a word or phrase.

**`evals/questions.csv`**
20 test questions written by hand, each with a reference answer and the article it comes from. Four types: simple facts, exact names or numbers, comparisons across two places, and questions the guide can't answer (to test that the system admits it).

**`map_gold.py`**
For each question, finds which chunk actually contains the answer, so search can be scored automatically.
- Output: `evals/gold_<set>.json`

**`eval_retrieval.py`**
Runs every question through search and checks where the correct chunk ranks.
- **Recall@5**: share of questions where the right chunk is in the top 5
- **MRR**: rewards ranking the right chunk near the top (1st = 1.0, 2nd = 0.5, 3rd = 0.33...)

**`eval_answers.py`**
Runs every question through the full system, then a second AI model (`gemini-3.8-flash`, deliberately different from the one answering) grades each answer against the reference answer.
- Reports answer accuracy, wrongful refusals, whether it correctly declines unanswerable questions, and invalid citations

**`evals/EXPERIMENTS.md`**
The log of every experiment: what changed, the before and after numbers, and what was learned.

---

## Results so far

| | Baseline (fixed chunks) | Section chunks |
|---|---|---|
| Recall@5 | 89% | 100% |
| MRR | 0.685 | 0.817 |
| Answer accuracy | 89% | 100% |

See `evals/EXPERIMENTS.md` for details and caveats.

---

## Tools at a glance

| Tool | What it's for |
|---|---|
| Python 3.12 + virtual environment | The language, plus an isolated setup so this project's packages don't clash with anything else |
| Git + GitHub | Saving versions of the code and sharing it |
| `bz2`, `xml.etree`, `re`, `json` | Built into Python: reading compressed files, XML and patterns, and saving data |
| `mwparserfromhell` | Cleaning wiki formatting |
| `numpy` | Fast math on the embedding vectors |
| `google-genai` | Calling Google's Gemini models for embeddings and answers |
| `pydantic` | Making the AI reply in a fixed, checkable format |
| `python-dotenv` | Keeping the API key out of the code |

---

## Rebuilding everything from scratch

The `data` folder isn't stored on GitHub (it's large and can be rebuilt). Run these in order from the project folder, with the virtual environment active and a `GEMINI_API_KEY` in `.env`:

```
mkdir data\raw data\processed
curl.exe -L -o data\raw\enwikivoyage.xml.bz2 https://dumps.wikimedia.org/enwikivoyage/latest/enwikivoyage-latest-pages-articles.xml.bz2
pip install mwparserfromhell google-genai python-dotenv numpy pydantic
python src\build_hierarchy.py
python src\select_region.py
python src\extract_articles.py
python src\clean_all.py
python src\chunk_structured.py
python src\embed_chunks.py structured
set CHUNK_SET=structured
python src\map_gold.py
python src\eval_retrieval.py
python src\eval_answers.py
```

Note: Wikivoyage is updated constantly, so a fresh download will give slightly different counts.

---

## How this was built

I built this project with Claude as an AI pair programmer. I made the design decisions, wrote and verified the evaluation set, ran all experiments, and diagnosed failures; Claude generated most of the code from my direction and explained the concepts along the way. Every number here comes from scripts in this repo.