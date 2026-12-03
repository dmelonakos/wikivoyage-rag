import hmac
import csv
import os
import random
import sys

# Defaults for the deployed app: the packaged 768-dim float16 index in deploy_data
os.environ.setdefault("CHUNK_SET", "deploy")
os.environ.setdefault("DATA_DIR", "deploy_data")
sys.path.insert(0, "src")

import streamlit as st

from generate import ask
from search import chunks

MAX_QUESTIONS = 15  # per visit, to protect against runaway API costs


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


st.set_page_config(page_title="Western Europe Travel Assistant")


# ---------- Password screen ----------
def check_password():
    """Return True if the visitor has entered the right password this visit."""
    password = os.environ.get("APP_PASSWORD")
    if not password:
        # Fail closed: if no password is configured, don't open the app to everyone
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
    st.stop()  # stop here: nothing below this line runs until the password is right

# ---------- Sidebar: how it works ----------
with st.sidebar:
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

if "examples" not in st.session_state:
    st.session_state.examples = pick_examples()
if "asked" not in st.session_state:
    st.session_state.asked = 0

st.write("Try an example:")
example_clicked = False
for i, example in enumerate(st.session_state.examples):
    if st.button(example, key=f"example_{i}"):
        st.session_state.question = example
        example_clicked = True

if st.button("Show different examples"):
    st.session_state.examples = pick_examples()
    st.rerun()

with st.form("ask_form"):
    st.text_input("Ask a travel question", key="question")
    submitted = st.form_submit_button("Ask")

question = st.session_state.get("question", "")

if (submitted or example_clicked) and question:
    if st.session_state.asked >= MAX_QUESTIONS:
        st.info(f"This demo allows {MAX_QUESTIONS} questions per visit. Reload the page to continue.")
    else:
        st.session_state.asked += 1

        with st.spinner("Searching the guide..."):
            result = ask(question)

        if result["found"]:
            st.markdown(result["answer"])
        else:
            st.warning(result["answer"])

        st.caption(f"Search {result['search_seconds']}s  |  Answer {result['llm_seconds']}s")

        if result["citations"]:
            st.subheader("Sources")
            lookup = chunk_lookup()
            for cid in result["citations"]:
                chunk = lookup.get(cid)
                if chunk:
                    with st.expander(f"{cid}  ({chunk['country']})"):
                        st.text(chunk["text"])