import sys
import time

from google.genai import types
from pydantic import BaseModel

from retrieve import search
from search import client

LLM_MODEL = "gemini-3.5-flash"
TOP_K = 5

PROMPT = """You are a travel assistant. Answer the question using ONLY the numbered sources below.

Rules:
- Every factual claim must cite the source ID in brackets, like [Zermatt#c2].
- If the sources do not contain the answer, set "found" to false and briefly say what is missing.
  Do not use outside knowledge, and do not guess.
- Be careful about near-misses: a source about a similar but different thing does not answer the question.
- Before deciding the answer isn't in the sources, check whether a source answers it indirectly. You may use general knowledge to connect the question's words to the sources, but every fact about places, prices, times or rules must come from the sources.
- Lead with what the person most needs to know. If the question rests on a mistaken assumption, correct it in the first sentence.
- Keep the answer short and practical.

Sources:
{sources}

Question: {question}"""


class Answer(BaseModel):
    answer: str
    citations: list[str]
    found: bool


def format_sources(results):
    parts = []
    for chunk, _ in results:
        parts.append(f"[{chunk['chunk_id']}] (Article: {chunk['title']}, {chunk['country']})\n{chunk['text']}")
    return "\n\n".join(parts)


def ask(question, k=TOP_K):
    t0 = time.time()
        results = search(question, k=k)
    t1 = time.time()

    response = client.models.generate_content(
        model=LLM_MODEL,
        contents=PROMPT.format(sources=format_sources(results), question=question),
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
            response_schema=Answer,
        ),
    )
    t2 = time.time()

    parsed = response.parsed
    retrieved_ids = [chunk["chunk_id"] for chunk, _ in results]
    invalid = [c for c in parsed.citations if c not in retrieved_ids]

    return {
        "question": question,
        "answer": parsed.answer,
        "found": parsed.found,
        "citations": parsed.citations,
        "invalid_citations": invalid,
        "retrieved": retrieved_ids,
        "search_seconds": round(t1 - t0, 2),
        "llm_seconds": round(t2 - t1, 2),
    }


if __name__ == "__main__":
    question = " ".join(sys.argv[1:])
    r = ask(question)
    print(f"Question:  {r['question']}")
    print()
    print(f"Answer:    {r['answer']}")
    print()
    print(f"Found:     {r['found']}")
    print(f"Citations: {', '.join(r['citations']) or '-'}")
    if r["invalid_citations"]:
        print(f"WARNING - cited chunks that were not provided: {r['invalid_citations']}")
    print(f"Retrieved: {', '.join(r['retrieved'])}")
    print(f"Time:      search {r['search_seconds']}s, answer {r['llm_seconds']}s")