from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# The database file lives in backend/data/ (already in .gitignore)
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "devmind.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}")
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass