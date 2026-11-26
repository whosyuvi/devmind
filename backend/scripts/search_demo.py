"""Demo: ask a question about pallets/click and print the best matching chunks."""
import sys

from app.search import search_repo

OWNER = "pallets"
NAME = "click"


def main() -> None:
    if len(sys.argv) != 2:
        print('Usage: python -m scripts.search_demo "your question"')
        return

    question = sys.argv[1]
    results, missing = search_repo(OWNER, NAME, question, top_k=5)

    if missing:
        print(f"Warning: {missing} chunks have no vector yet, they were skipped.")

    for score, chunk in results:
        location = f"{chunk['file_path']}:{chunk['start_line']}-{chunk['end_line']}"
        preview = chunk["text"][:120].replace("\n", " ")
        print(f"{score:.3f}  {location}")
        print(f"       {preview}")


if __name__ == "__main__":
    main()