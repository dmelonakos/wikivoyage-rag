import os

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # reads GEMINI_API_KEY from the .env file
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

MODEL = "gemini-embedding-001"
DIMS = 768  # length of each vector; smaller is faster and cheaper to store


def embed(texts, task_type):
    """Embed a list of texts and return unit-length vectors."""
    result = client.models.embed_content(
        model=MODEL,
        contents=texts,
        config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=DIMS),
    )
    vectors = np.array([e.values for e in result.embeddings])
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


question = "How do I get from the airport to the city centre?"

passages = [
    "Tram line T2 connects the airport to the main train station.",
    "Taxis charge a flat rate of 25 euros to anywhere in the historic center.",
    "The cathedral was built between 1958 and 1965 on the site of an old prison.",
    "Bicycles are banned in the main city.",
    "Traditional brewery pubs serve Kolsch beer near the Dom.",
]

q_vec = embed([question], "RETRIEVAL_QUERY")[0]
p_vecs = embed(passages, "RETRIEVAL_DOCUMENT")

print(f"Each text becomes a list of {len(q_vec)} numbers.")
print(f"First 5 numbers of the question's vector: {q_vec[:5].round(3)}")
print()

scores = p_vecs @ q_vec  # cosine similarity
print(f"Question: {question}")
print()
print("Passages ranked by similarity:")
for score, text in sorted(zip(scores, passages), reverse=True):
    print(f"  {score:.3f}  {text}")