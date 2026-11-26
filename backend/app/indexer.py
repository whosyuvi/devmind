import sys
from collections.abc import Callable

from app.chunker import chunk_text, read_text
from app.db import Base, engine
from app.embedder import DIM, MODEL, embed_texts, format_document
from app.ingest import clone_repo, list_eligible_files, parse_github_url
from app.store import get_embedded_hashes, get_repo_chunks, save_embeddings, save_repo_chunks
from app.vectors import input_hash

# Save vectors after every 100 embedded inputs, so a crash never loses much work.
SAVE_EVERY = 100


def embed_missing_chunks(
    owner: str,
    name: str,
    embed_fn: Callable[[list[str]], list[list[float]]] = embed_texts,
) -> dict:
    """Embed every chunk of a repo that has no stored vector yet. Safe to run many times."""
    # 1. Build the exact text sent to the model for each chunk and fingerprint it.
    #    Identical inputs collapse into one entry because the dict key is the hash.
    inputs: dict[str, str] = {}
    for chunk in get_repo_chunks(owner, name):
        text = format_document(chunk["file_path"], chunk["text"])
        inputs[input_hash(text)] = text

    # 2. Skip every input that already has a vector for this model and size.
    already = get_embedded_hashes(MODEL, DIM)
    missing = [(h, text) for h, text in inputs.items() if h not in already]

    # 3. Embed the rest in slices and save after each slice.
    for start in range(0, len(missing), SAVE_EVERY):
        piece = missing[start : start + SAVE_EVERY]
        vectors = embed_fn([text for _, text in piece])
        pairs = [(h, v) for (h, _), v in zip(piece, vectors, strict=True)]
        save_embeddings(pairs, MODEL, DIM)
        print(f"  embedded {min(start + SAVE_EVERY, len(missing))}/{len(missing)}")

    return {
        "unique_inputs": len(inputs),
        "already_stored": len(inputs) - len(missing),
        "newly_embedded": len(missing),
    }


def main():
    if len(sys.argv) != 2:
        print("Usage: python -m app.indexer <github-repo-url>")
        return

    url = sys.argv[1]
    owner, name = parse_github_url(url)

    Base.metadata.create_all(engine)  # creates the tables if they don't exist yet

    repo_path = clone_repo(url)
    chunks = []
    for f in list_eligible_files(repo_path):
        text = read_text(repo_path / f["path"])
        if text is not None:
            chunks.extend(chunk_text(f["path"], text))

    stored = save_repo_chunks(owner, name, chunks)
    print(f"Chunks created: {len(chunks)}")
    print(f"Chunks now in database for {owner}/{name}: {stored}")

    print("Embedding chunks...")
    stats = embed_missing_chunks(owner, name)
    print(f"Unique inputs: {stats['unique_inputs']}")
    print(f"Already embedded (skipped): {stats['already_stored']}")
    print(f"Newly embedded: {stats['newly_embedded']}")


if __name__ == "__main__":
    main()