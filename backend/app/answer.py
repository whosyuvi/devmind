"""Answer generation (RAG): ask Gemini a question using only the retrieved chunks."""
import time
from dataclasses import asdict, dataclass

from google.genai import errors, types

from app.embedder import _get_client
from app.search import search_repo

GENERATION_MODEL = "gemini-3.6-flash"
GENERATION_ATTEMPTS = 3
GENERATION_TIMEOUT_MS = 60_000  # give up on one request after 60 seconds

SYSTEM_RULES = (
    "You answer questions about a code repository. "
    "Use ONLY the numbered sources provided. "
    "Cite sources inline like [1] or [2] right after the claim they support. "
    "If the sources do not contain the answer, say so clearly instead of guessing."
)


@dataclass
class Source:
    number: int
    file_path: str
    start_line: int
    end_line: int
    text: str


def build_prompt(question: str, sources: list[Source]) -> str:
    """Put the numbered sources and the question into one prompt."""
    blocks = []
    for s in sources:
        header = f"[{s.number}] {s.file_path} (lines {s.start_line}-{s.end_line})"
        blocks.append(f"{header}\n{s.text}")
    joined = "\n\n".join(blocks)
    return f"{SYSTEM_RULES}\n\nSOURCES:\n{joined}\n\nQUESTION: {question}\n\nANSWER:"


def _generate_with_retry(prompt: str):
    """Call Gemini for an answer. Retry on 503 and on timeouts, with a timeout per attempt."""
    for attempt in range(1, GENERATION_ATTEMPTS + 1):
        print(f"  Calling {GENERATION_MODEL} (attempt {attempt}/{GENERATION_ATTEMPTS})...")
        try:
            return _get_client().models.generate_content(
                model=GENERATION_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    http_options=types.HttpOptions(timeout=GENERATION_TIMEOUT_MS),
                ),
            )
        except errors.ServerError as exc:
            print(f"  Server error: {exc.code} {exc.message}")
            if attempt == GENERATION_ATTEMPTS:
                raise
            time.sleep(2**attempt)
        except TimeoutError:
            print("  Request timed out.")
            if attempt == GENERATION_ATTEMPTS:
                raise
            time.sleep(2**attempt)


def answer_question(owner: str, name: str, question: str, top_k: int = 5) -> dict:
    """Retrieve the best chunks, ask Gemini to answer from them, and return answer plus sources."""
    print("Searching chunks...")
    results, missing = search_repo(owner, name, question, top_k=top_k)

    sources = [
        Source(
            number=i,
            file_path=chunk["file_path"],
            start_line=chunk["start_line"],
            end_line=chunk["end_line"],
            text=chunk["text"],
        )
        for i, (_, chunk) in enumerate(results, start=1)
    ]

    # No sources means no point asking Gemini, and it saves quota.
    if not sources:
        return {
            "answer": "No matching sources found. Run the indexer for this repo first.",
            "sources": [],
            "missing_vectors": missing,
        }

    response = _generate_with_retry(build_prompt(question, sources))

    return {
        "answer": response.text or "",
        "sources": [asdict(s) for s in sources],
        "missing_vectors": missing,
    }