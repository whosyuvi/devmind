"""Semantic search: find the chunks of one repo that are closest to a question."""
import heapq

from app.embedder import DIM, MODEL, embed_query, format_document
from app.store import get_repo_chunks, load_vectors
from app.vectors import input_hash


def dot(a: list[float], b: list[float]) -> float:
    """Dot product. For normalized vectors this equals cosine similarity."""
    return sum(x * y for x, y in zip(a, b))


def rank(
    query_vector: list[float],
    candidates: list[tuple[dict, list[float]]],
    top_k: int = 5,
) -> list[tuple[float, dict]]:
    """Return the top_k (score, chunk) pairs, best match first."""
    scored = [(dot(query_vector, vector), chunk) for chunk, vector in candidates]
    return heapq.nlargest(top_k, scored, key=lambda pair: pair[0])


def search_repo(owner: str, name: str, question: str, top_k: int = 5):
    """Return (results, missing_count). missing_count is chunks that have no vector yet."""
    vectors = load_vectors(MODEL, DIM)

    candidates = []
    missing = 0
    for chunk in get_repo_chunks(owner, name):
        # Must build the exact same input text and hash as the indexer did.
        text = format_document(chunk["file_path"], chunk["text"])
        vector = vectors.get(input_hash(text))
        if vector is None:
            missing += 1
            continue
        candidates.append((chunk, vector))

    query_vector = embed_query(question)
    return rank(query_vector, candidates, top_k), missing