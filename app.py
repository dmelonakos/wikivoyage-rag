import csv
import hmac
import os
import random
import re
import sys

# Defaults for the deployed app: the packaged 768-dim float16 index in deploy_data
os.environ.setdefault("CHUNK_SET", "deploy")
os.environ.setdefault("DATA_DIR", "deploy_data")
sys.path.insert(0, "src")

import streamlit as st

from generate import ask
from followup import standalone_question
from search import chunks

MAX_QUESTIONS = 15  # per visit, to protect against runaway API costs

# Turns "12" into "¹²"
SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")

# Matches a citation bracket like " [Zermatt#s3]" or " [Liechtenstein#s8, Vaduz#s3]"
CITATION_RE = re.compile(r"\s*\[([^\[\]]*#[^\[\]]*)\]")


@st.cache_resource
def chunk_lookup():
    """Build a chunk_id -> chunk dictionary once, and reuse it on every rerun."""
    return {c["chunk_id"]: c for c in chunks}


@st.cache_data
def example_pool():
    """Answerable questions from the test set, used as example buttons."""
    with open("evals/questions.csv", encoding="utf-8-sig") as f:
        return [
            row["question"].strip()
            for row in csv.DictReader(f)
            if row.get("question", "").strip() and row.get("type", "").strip() != "none"
        ]


def pick_examples():
    return random.sample(example_pool(), 3)


def number_citations(answer, lookup):
    """Replace [chunk_id] tags with superscript numbers.
    Returns the new text and the list of cited chunk IDs in number order."""
    numbers = {}  # chunk_id -> its number

    def replace(match):
        marks = []
        for cid in match.group(1).split(","):
            cid = cid.strip()
            if cid not in lookup:
                continue  # ignore anything that isn't a real chunk
            if cid not in numbers:
                numbers[cid] = len(numbers) + 1
            marks.append(str(numbers[cid]).translate(SUPERSCRIPT))
        return ",".join(marks)

    text = CITATION_RE.sub(replace, answer)
    ordered = sorted(numbers, key=numbers.get)
    return text, ordered


def show_answer(msg, lookup):
    """Draw one assistant answer with its numbered source list."""
    if msg.get("rewritten"):
        st.caption(f"Searched for: {msg['rewritten']}")
    if msg["found"]:
        st.markdown(msg["content"])
    else:
        st.warning(msg["content"])
    st.caption(msg["timing"])

    for n, cid in enumerate(msg["sources"], start=1):
        chunk = lookup[cid]
        header, _, body = chunk["text"].partition("\n\n")  # first line is "Place > Section"
        with st.expander(f"{n}. {header}  ({chunk['country']})"):
            st.text(body)


st.set_page_config(page_title="Western Europe Travel Assistant")


# ---------- Password screen ----------
def check_password():
    """Return True if the visitor has entered the right password this visit."""
    password = os.environ.get("APP_PASSWORD")
    if not password:
        st.error("This app isn't configured yet. (No APP_PASSWORD secret set.)")
        return False

    if st.session_state.get("authenticated"):
        return True

    st.title("Western Europe Travel Assistant")
    with st.form("login"):
        entered = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Enter")

    if submitted:
        if hmac.compare_digest(entered, password):
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("Incorrect password.")
    return False


if not check_password():
    st.stop()

# ---------- Session setup ----------
if "messages" not in st.session_state:
    st.session_state.messages = []  # the chat history
if "examples" not in st.session_state:
    st.session_state.examples = pick_examples()
if "asked" not in st.session_state:
    st.session_state.asked = 0

lookup = chunk_lookup()

# ---------- Sidebar ----------
with st.sidebar:
    if st.button("New chat"):
        st.session_state.messages = []
        st.session_state.examples = pick_examples()
        st.rerun()

    st.header("How it works")
    st.markdown(
        "1. **Search:** your question is compared by meaning with 58,738 passages "
        "from 5,242 Wikivoyage articles covering Western Europe.\n"
        "2. **Answer:** the 5 closest passages go to Google Gemini, which must answer "
        "only from them and cite every claim.\n"
        "3. **Honesty:** if the guide doesn't cover something, the assistant says so "
        "instead of guessing.\n\n"
        "**Tested on 40 hand-written questions:**\n"
        "- Right passage in the top 5: 97%\n"
        "- Answer accuracy: 99%\n"
        "- Unanswerable questions correctly declined: 100%"
    )
    st.markdown("[See the code on GitHub](https://github.com/dmelonakos/wikivoyage-rag)")
    st.caption("Travel content from Wikivoyage (CC BY-SA). Information may be out of date.")

# ---------- Main page ----------
st.title("Western Europe Travel Assistant")
st.caption("Answers from 5,242 Wikivoyage travel guides, with sources.")

# Show the conversation so far
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            show_answer(msg, lookup)

question = None

# Example buttons only when the chat is empty
if not st.session_state.messages:
    st.write("Try an example:")
    for i, example in enumerate(st.session_state.examples):
        if st.button(example, key=f"example_{i}"):
            question = example
    if st.button("Show different examples"):
        st.session_state.examples = pick_examples()
        st.rerun()

typed = st.chat_input("Ask a travel question")
if typed:
    question = typed

if question:
    if st.session_state.asked >= MAX_QUESTIONS:
        st.info(f"This demo allows {MAX_QUESTIONS} questions per visit. Reload the page to continue.")
    else:
        st.session_state.asked += 1
        history = list(st.session_state.messages)  # the conversation before this question
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Searching the guide..."):
                standalone = standalone_question(question, history)
                result = ask(standalone)
            text, sources = number_citations(result["answer"], lookup)
            msg = {
                "role": "assistant",
                "rewritten": standalone if standalone != question else None,
                "content": text,
                "found": result["found"],
                "sources": sources,
                "timing": f"Search {result['search_seconds']}s  |  Answer {result['llm_seconds']}s",
            }
            show_answer(msg, lookup)

        st.session_state.messages.append(msg)