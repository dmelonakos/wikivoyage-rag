\# Western Europe Travel Assistant



A question-answering system for travelers, built on 5,242 Wikivoyage articles. Ask a question in plain English; it finds the most relevant passages, and an AI model writes an answer that cites them. If the guide doesn't cover something, it says so instead of guessing.



\*\*Live demo:\*\* https://wikivoyage-rag.streamlit.app (password available on request)



!\[Screenshot of the app](docs/screenshot.png)

!\[Screenshot of the app](docs/screenshot1.png)


\---



\## Results



Measured on 40 hand-written test questions, including deliberate traps: near-miss passages, questions phrased nothing like the guide, non-English place names, conflicting sources, and questions the guide can't answer.



| Metric | Result |

|---|---|

| Right passage in the top 5 search results (recall@5) | \*\*97%\*\* |

| Answer accuracy (graded by a separate AI judge) | \*\*99%\*\* |

| Unanswerable questions correctly declined | \*\*100%\*\* |

| Citations pointing to passages the model wasn't given | \*\*0\*\* |

| Average response time | \~5 seconds |



\---



\## How it works



```mermaid

flowchart LR

&#x20;   A\[Wikivoyage download<br/>81,000 pages] --> B\[Filter to Western Europe<br/>5,242 articles]

&#x20;   B --> C\[Clean wiki markup<br/>keep listings + headings]

&#x20;   C --> D\[Split by section<br/>58,738 chunks]

&#x20;   D --> E\[Gemini embeddings<br/>768 numbers per chunk]

&#x20;   Q\[User question] --> R\[Rewrite follow-ups<br/>into standalone questions]

&#x20;   R --> S\[Vector search<br/>top 5 chunks]

&#x20;   E --> S

&#x20;   S --> G\[Gemini writes answer<br/>only from sources, cites each claim]

&#x20;   G --> V\[Code checks every citation]

&#x20;   V --> U\[Answer + numbered sources]

```



1\. \*\*Data preparation:\*\* stream the compressed Wikivoyage dump, trace each article up its region hierarchy to its country, and keep Western Europe. Clean the wiki markup while preserving venue listings (names, addresses, hours, prices) and section headings.

2\. \*\*Chunking:\*\* split articles at section boundaries, and label each chunk with where it comes from (e.g. `Porto > Eat`).

3\. \*\*Search:\*\* embed the question and compare it with every chunk by meaning.

4\. \*\*Answering:\*\* the top 5 chunks go to Gemini with strict rules: answer only from the sources, cite every claim, and decline when the answer isn't there. Code then verifies every citation.

5\. \*\*Follow-ups:\*\* a small model rewrites follow-up questions ("What about Salzburg?") into standalone ones before searching.



Full walkthrough of every script: \[PIPELINE.md](PIPELINE.md)



\---



\## Experiments



Every change was measured against the test set before being kept. Full details, including failure analysis: \[evals/EXPERIMENTS.md](evals/EXPERIMENTS.md)



| # | Change | Result | Decision |

|---|---|---|---|

| 0 | Baseline: fixed 350-word chunks | recall@5 89%, answer accuracy 89% (20 questions) | Starting point |

| 1 | Section-based chunks with `Place > Section` labels | recall@5 89% -> 100%, answers 89% -> 100% | \*\*Kept\*\* |

| 2 | Answer prompt: allow concept connections, correct mistaken assumptions | answers 93% -> 99% on 40 questions, refusals still 100% | \*\*Kept\*\* |

| 3 | Query expansion (AI rewrites the question into extra searches) | Partly fixed one hard case, but recall@5 fell 97% -> 92% | \*\*Rejected\*\* |

| 4 | Shrink index for deployment | float16: no loss. Cutting to 256 dimensions: recall@5 97% -> 78% | \*\*Kept float16 only\*\* (180 MB -> 90 MB) |



\### Lessons



\- \*\*Audit failures before fixing them.\*\* Two of three apparent system failures turned out to be errors in my own test answers. One came from a search helper that cut lines short and hid the evidence.

\- \*\*Measure everything, not just the case you're fixing.\*\* Query expansion helped the question it targeted but quietly hurt several easy ones (query drift).

\- \*\*Change one thing at a time.\*\* The first index-shrinking test changed two settings at once; re-running each separately showed that half precision was free and fewer dimensions caused the drop.

\- \*\*A perfect score means the test is too easy.\*\* After hitting 100% on 20 questions, I wrote 20 harder ones designed around known failure modes.



\---



\## Known limitations



\- \*\*Conflicting sources the question doesn't name.\*\* "Which airport for Florence?" finds Florence's advice but not Pisa's competing claim, so the answer can't mention the disagreement.

\- \*\*Some details are lost in cleaning.\*\* Wikivoyage templates for metro stations, airport codes and some prices are removed along with the markup.

\- \*\*Small test set.\*\* 40 questions; each one moves accuracy by about 3 points. Answers also vary slightly between runs.

\- \*\*Follow-up questions\*\* are tested by hand, not yet in the automated evaluation.

\- \*\*Snapshot data.\*\* Content reflects Wikivoyage as of December 2026, and some prices or hours will be out of date.



\---



\## Tech stack



Python 3.12 · Google Gemini (`gemini-embedding-001`, `gemini-3.5-flash`, `gemini-3.5-flash-lite`) · NumPy · Pydantic · mwparserfromhell · Streamlit (Community Cloud)



\## Running it locally



Requires Python 3.12 and a Gemini API key. On Windows:



```

git clone https://github.com/dmelonakos/wikivoyage-rag.git

cd wikivoyage-rag

py -3.12 -m venv .venv

.venv\\Scripts\\activate

pip install -r requirements.txt

```



Create a `.env` file containing `GEMINI\_API\_KEY=...` and `APP\_PASSWORD=...`, then run `streamlit run app.py`. The packaged search index in `deploy\_data/` is included, so no data processing is needed. To rebuild everything from the raw download, see \[PIPELINE.md](PIPELINE.md).



\---



\## How this was built



I built this project with Claude as an AI pair programmer. I made the design decisions, wrote and verified the evaluation set, ran every experiment, and diagnosed the failures; Claude generated most of the code from my direction and explained the concepts along the way. Every number in this README comes from scripts and result files in this repo.



\## Data and license



Travel content from \[Wikivoyage](https://en.wikivoyage.org), available under the \[Creative Commons Attribution-ShareAlike 4.0 license](https://creativecommons.org/licenses/by-sa/4.0/). The processed data in `deploy\_data/` is derived from it and shared under the same license.

