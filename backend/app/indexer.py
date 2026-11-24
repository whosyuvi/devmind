import sys

from app.chunker import chunk_text, read_text
from app.db import Base, engine
from app.ingest import clone_repo, list_eligible_files, parse_github_url
from app.store import save_repo_chunks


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


if __name__ == "__main__":
    main()