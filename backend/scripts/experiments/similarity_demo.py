"""Demo: check that embeddings capture meaning and that batching keeps order."""
from app.embedder import embed_texts, format_document

SENTENCES = [
    "How do I log in a user?",
    "Authenticate the user with a password",
    "Recipe for banana bread",
]


def dot(a: list[float], b: list[float]) -> float:
    """Dot product; equals cosine similarity for normalized vectors."""
    return sum(x * y for x, y in zip(a, b))


def main() -> None:
    docs = [format_document("demo", s) for s in SENTENCES]
    vectors = embed_texts(docs)

    print("login vs authenticate:", round(dot(vectors[0], vectors[1]), 3))
    print("login vs banana bread:", round(dot(vectors[0], vectors[2]), 3))

    # Order check: embedding one text alone must match its slot in the batch.
    single = embed_texts([docs[0]])[0]
    print("batch vs single (should be ~1.0):", round(dot(vectors[0], single), 3))


if __name__ == "__main__":
    main()