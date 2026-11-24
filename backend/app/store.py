from sqlalchemy import delete, func, select

from app.db import SessionLocal
from app.models import Chunk, Repository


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