\# Experiment log



\## Baseline: fixed 350-word chunks, vector search, top 5, gemini-3.5-flash

Date: 2026-12-01. 20 questions (18 answerable, 2 unanswerable).



Retrieval

\- recall@1 44%, recall@5 89%, recall@10 94%, recall@20 100%, MRR 0.685



Answers

\- Answer accuracy 89%, 2 wrongful refusals, refusal accuracy 100%

\- 0 invalid citations, 3.9s average per question



Failure analysis

\- q19 (retrieval failure): question about two cities; the Florence chunk ranked 10th, outside the top 5.

\- q11 (chunking failure): Porto#c18 says "take the blue metro line A to get there", but

&#x20; "Matosinhos" fell into the previous chunk. The model correctly refused, since the chunk alone

&#x20; doesn't say where "there" is.

\- q18 (labeling gap): the answer was correct, but it came from chunks I hadn't labeled as correct

&#x20; (Liechtenstein#c8, Vaduz#c3). Retrieval metrics undercount when the same fact appears in several places.



Next experiment

\- Section-based chunks with "Article > Section" headers, to fix the context loss seen in q11.

