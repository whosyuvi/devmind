import hashlib
import sys
from pathlib import Path

from app.ingest import clone_repo, list_eligible_files

CHUNK_LINES = 40    # each chunk has up to 40 lines
OVERLAP_LINES = 5   # the last 5 lines of a chunk repeat at the start of the next one


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None  # not a readable text file, skip it


def chunk_text(file_path: str, text: str,
               chunk_lines: int = CHUNK_LINES,
               overlap: int = OVERLAP_LINES) -> list[dict]:
    if chunk_lines <= overlap:
        raise ValueError("chunk_lines must be bigger than overlap")

    lines = text.splitlines()
    chunks = []
    step = chunk_lines - overlap
    start = 0

    while start < len(lines):
        end = min(start + chunk_lines, len(lines))
        body = "\n".join(lines[start:end])
        if body.strip():  # skip chunks that are only blank lines
            chunks.append({
                "file_path": file_path,
                "start_line": start + 1,  # humans count lines from 1
                "end_line": end,
                "text": body,
                "content_hash": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            })
        if end == len(lines):
            break
        start += step

    return chunks


def main():
    if len(sys.argv) != 2:
        print("Usage: python -m app.chunker <github-repo-url>")
        return

    repo_path = clone_repo(sys.argv[1])
    files = list_eligible_files(repo_path)

    all_chunks = []
    skipped = 0
    for f in files:
        text = read_text(repo_path / f["path"])
        if text is None:
            skipped += 1
            continue
        all_chunks.extend(chunk_text(f["path"], text))

    print(f"Files read: {len(files) - skipped}  (unreadable, skipped: {skipped})")
    print(f"Total chunks: {len(all_chunks)}")
    print(f"Unique chunks (by hash): {len({c['content_hash'] for c in all_chunks})}")

    sample = next((c for c in all_chunks if c["file_path"].endswith(".py")), None)
    if sample:
        print(f"\nSample chunk: {sample['file_path']}  lines {sample['start_line']}-{sample['end_line']}")
        print("\n".join(sample["text"].splitlines()[:5]))


if __name__ == "__main__":
    main()