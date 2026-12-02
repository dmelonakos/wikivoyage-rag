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





\## Test set expanded to 40 questions + corrected baseline

Date: 2026-12-02. Config: section chunks, vector search, top 5, gemini-3.5-flash.



New questions (q21-q40) target: conflicting sources, vague wording, non-English names,

district articles, near-miss traps, and more unanswerable questions. New type: "conflict".



Retrieval (35 answerable): recall@1 63%, recall@5 97%, recall@10 97%, MRR 0.891

\- Vague wording was NOT hard for retrieval: "mechanical clock with jousting knights" found

&#x20; the Glockenspiel at rank 1; "surrealist art" found Dali at rank 1.

\- Only miss: q21 (Florence airport). The Pisa chunk ranked 15th; nothing in the question

&#x20; points to Pisa.



Test-set errors found and fixed

\- q24: labeled "none", but Paris#s38 says "the Orsay Museum is closed on Mondays".

&#x20; My check missed it because find\_in\_article.py cut lines at 200 characters.

&#x20; Fixed the helper to show text around the match; changed q24 to a fact question.

\- q40: reference said a flat "No", but the guide says coffeeshops do also sell coffee.

&#x20; Reworded the reference answer.

\- Lesson: 2 of 3 apparent system failures were labeling errors. Audit failures before

&#x20; changing the system.



Corrected baseline (answers): accuracy 93%, fully correct 92%, 1 wrongful refusal,

refusal accuracy 100% (4/4), 0 invalid citations, 4.0s average.



Remaining failures

\- q25 (generation, too literal): Barcelona and Figueres chunks were retrieved, but the model

&#x20; refused because the sources never say "surrealist".

\- q40 (generation, inconsistent): one run mentioned cannabis, the next led with "yes".

&#x20; Same system, different answers: single runs are noisy.

\- q21 (retrieval): Pisa's competing advice is never retrieved, so the answer can't mention

&#x20; the disagreement.



Cleaning bugs noticed (not yet fixed): some templates are deleted along with useful text,

e.g. metro station names (Paris), airport codes (Nice), some prices (Amsterdam).



Next experiment: improve the answer prompt for q25 and q40 without breaking refusals.





\## Experiment 2: Answer prompt v2 (my rules)

Date: 2026-12-02. Same as corrected baseline, but two new prompt rules:

\- Before deciding the answer isn't in the sources, check whether a source answers it

&#x20; indirectly. General knowledge may connect the question's words to the sources

&#x20; (e.g. Dali was a surrealist), but facts about places, prices, times or rules must

&#x20; come from the sources.

\- Lead with what the person most needs to know; correct mistaken assumptions in the

&#x20; first sentence.



Prediction (before running): q25 and q40 improve; risk that q38 or q31 stop being declined.



Results (corrected baseline -> v2)

\- Answer accuracy 93% -> 99%, fully correct 92% -> 97%

\- Wrongful refusals 1 -> 0, refusal accuracy 100% -> 100%

\- Invalid citations 0 -> 0, average time 4.0s -> 4.8s

\- Fixed: q25 (surrealist -> Dali/Figueres), q40 (leads with the cannabis point)

\- Guardrail held: q38 and q31 still declined

\- Remaining: q21 partial (retrieval never finds the Pisa chunk)



Caveat: single run; answers vary between runs. Re-run to confirm.

