from google.genai import types
from pydantic import BaseModel

from search import client

REWRITE_MODEL = "gemini-3.5-flash-lite"  # small, fast model: this only rewrites the question

PROMPT = """You rewrite follow-up questions for a travel-guide search engine.

Given the conversation so far and the latest question, rewrite the latest question so it
can be understood on its own, without the conversation.
- Keep the user's meaning. Only add the places or topics it refers back to.
- If the latest question already makes sense on its own, return it unchanged.

Conversation:
{history}

Latest question: {question}"""


class Rewrite(BaseModel):
    question: str


def standalone_question(question, history):
    """Rewrite a follow-up question into a standalone one, using recent chat history."""
    if not history:
        return question  # first question in the chat: nothing to rewrite

    # Use only the last 3 exchanges, and trim long answers, to keep the prompt small
    lines = []
    for m in history[-6:]:
        lines.append(f"{m['role'].capitalize()}: {m['content'][:500]}")

    response = client.models.generate_content(
        model=REWRITE_MODEL,
        contents=PROMPT.format(history="\n".join(lines), question=question),
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
            response_schema=Rewrite,
        ),
    )
    rewritten = response.parsed.question.strip()
    return rewritten or question