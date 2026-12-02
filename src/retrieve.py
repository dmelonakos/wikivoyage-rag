import os

from expand import expanded_search
from search import vector_search

# Which search to use: "vector" (original) or "expanded" (query expansion + RRF)
SEARCH_MODE = os.environ.get("SEARCH_MODE", "vector")


def search(question, k=5):
    if SEARCH_MODE == "expanded":
        return expanded_search(question, k=k)
    return vector_search(question, k=k)