"""Demo: ask a question about pallets/click and print the answer with its sources."""
import sys

from app.answer import answer_question

OWNER = "pallets"
NAME = "click"


def main() -> None:
    if len(sys.argv) != 2:
        print('Usage: python -m scripts.ask_demo "your question"')
        return

    result = answer_question(OWNER, NAME, sys.argv[1], top_k=5)

    print(result["answer"])
    print("\nSources:")
    for s in result["sources"]:
        print(f"[{s['number']}] {s['file_path']}:{s['start_line']}-{s['end_line']}")


if __name__ == "__main__":
    main()