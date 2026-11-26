from sqlalchemy import ForeignKey, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(200))

    __table_args__ = (UniqueConstraint("owner", "name"),)


class Chunk(Base):
    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    repository_id: Mapped[int] = mapped_column(ForeignKey("repositories.id"), index=True)
    file_path: Mapped[str] = mapped_column(String(500))
    start_line: Mapped[int]
    end_line: Mapped[int]
    text: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64))

    # A repo can never have two chunks starting at the same line of the same file
    __table_args__ = (UniqueConstraint("repository_id", "file_path", "start_line"),)


class Embedding(Base):
    """One vector per (input text fingerprint, model, dimension).

    Deliberately NOT linked to chunks.id: chunks are deleted and re-created on
    every indexing run, so their ids change. The input hash stays the same.
    """

    __tablename__ = "embeddings"

    id: Mapped[int] = mapped_column(primary_key=True)
    input_hash: Mapped[str] = mapped_column(String(64), index=True)
    model: Mapped[str] = mapped_column(String(100))
    dim: Mapped[int]
    vector: Mapped[bytes] = mapped_column(LargeBinary)

    # Vectors from different models or sizes must never be mixed up
    __table_args__ = (UniqueConstraint("input_hash", "model", "dim"),)