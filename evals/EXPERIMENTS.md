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





\## Experiment 1: Section-based chunks with "Article > Section" headers

Date: 2026-12-01. Same 20 questions, same model (gemini-3.5-flash), same top 5.



Change

\- Split articles at ## sections, pack whole paragraphs/listings up to 350 words,

&#x20; and start each chunk with a header like "Porto > Eat".

\- Side effect: chunks got much smaller (avg 131 vs 319 words; 58,738 vs 26,338 chunks;

&#x20; 11,105 under 30 words). This changes structure AND size at once, so the gain

&#x20; can't yet be credited to structure alone.



Retrieval (baseline -> experiment 1)

\- recall@1 44% -> 61%, recall@5 89% -> 100%, recall@10 94% -> 100%, MRR 0.685 -> 0.817



Answers (baseline -> experiment 1)

\- Answer accuracy 89% -> 100%, wrongful refusals 2 -> 0

\- Refusal accuracy 100% (unchanged), invalid citations 0, 3.8s average



What it fixed

\- q11: the Porto chunk now keeps "Matosinhos" together with "metro line A".

\- q19: the Florence chunk moved from rank 10 to rank 2.



Caveat

\- With only 20 questions at 100%, the test set no longer separates good configs from great ones.



Next steps

1\. Write 30 more questions, focused on harder cases: multi-place, conflicting sources

&#x20;  (e.g. Florence vs Pisa airport advice), near-miss traps, non-English names.

2\. Size-matched control: fixed chunks of \~130 words, to separate structure from size.

3\. Hybrid search (keyword BM25 + vector, merged with RRF), then reranking.

4\. Hand-check 15 judge verdicts against my own grading.

