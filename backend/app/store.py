from sqlalchemy import delete, func, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.db import SessionLocal
from app.models import Chunk, Embedding, Repository
from app.vectors import bytes_to_vector, vector_to_bytes


def save_repo_chunks(owner: str, name: str, chunks: list[dict]) -> int:
    """Replace all stored chunks of a repo with the given ones. Safe to run many times."""
    with SessionLocal() as session:
        repo = session.scalar(
            select(Repository).where(Repository.owner == owner, Repository.name == name)
        )
        if repo is None:
            repo = Repository(owner=owner, name=name)
            session.add(repo)
            session.flush()  # gives the new repo its id

        session.execute(delete(Chunk).where(Chunk.repository_id == repo.id))
        session.add_all([Chunk(repository_id=repo.id, **c) for c in chunks])
        session.commit()

        return session.scalar(
            select(func.count()).select_from(Chunk).where(Chunk.repository_id == repo.id)
        )


def get_repo_chunks(owner: str, name: str) -> list[dict]:
    """Return the stored chunks of a repo, including their line numbers."""
    with SessionLocal() as session:
        rows = session.execute(
            select(Chunk.file_path, Chunk.start_line, Chunk.end_line, Chunk.text)
            .join(Repository, Repository.id == Chunk.repository_id)
            .where(Repository.owner == owner, Repository.name == name)
            .order_by(Chunk.id)
        ).all()
    return [
        {"file_path": fp, "start_line": start, "end_line": end, "text": text}
        for fp, start, end, text in rows
    ]


def get_embedded_hashes(model: str, dim: int) -> set[str]:
    """Return the input hashes that already have a stored vector for this model and size."""
    with SessionLocal() as session:
        rows = session.scalars(
            select(Embedding.input_hash).where(Embedding.model == model, Embedding.dim == dim)
        )
        return set(rows)


def load_vectors(model: str, dim: int) -> dict[str, list[float]]:
    """Return a mapping from input hash to vector for this model and size."""
    with SessionLocal() as session:
        rows = session.execute(
            select(Embedding.input_hash, Embedding.vector).where(
                Embedding.model == model, Embedding.dim == dim
            )
        ).all()
    return {input_hash: bytes_to_vector(blob) for input_hash, blob in rows}


def save_embeddings(items: list[tuple[str, list[float]]], model: str, dim: int) -> None:
    """Store (input_hash, vector) pairs. Hashes that already exist are silently skipped."""
    if not items:
        return

    rows = [
        {"input_hash": h, "model": model, "dim": dim, "vector": vector_to_bytes(v)}
        for h, v in items
    ]
    with SessionLocal() as session:
        session.execute(sqlite_insert(Embedding).values(rows).on_conflict_do_nothing())
        session.commit()