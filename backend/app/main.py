from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from google.genai import errors as genai_errors

from app.answer import answer_question
from app.search import search_repo

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="DevMind")


@app.get("/", include_in_schema=False)
def frontend() -> FileResponse:
    """Serve the single-page frontend."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict:
    """Simple check that the server is running."""
    return {"status": "ok"}


@app.get("/search")
def search(
    owner: str = Query(..., min_length=1, max_length=100),
    name: str = Query(..., min_length=1, max_length=200),
    q: str = Query(..., min_length=1, max_length=500),
    top_k: int = Query(5, ge=1, le=20),
) -> dict:
    """Return the chunks of one indexed repo that best match the question."""
    results, missing = search_repo(owner, name, q, top_k=top_k)

    if not results and missing:
        raise HTTPException(
            status_code=404,
            detail=f"No embedded chunks for {owner}/{name}. Run the indexer first.",
        )

    return {
        "question": q,
        "repo": f"{owner}/{name}",
        "missing_vectors": missing,
        "results": [
            {
                "score": round(score, 4),
                "file_path": chunk["file_path"],
                "start_line": chunk["start_line"],
                "end_line": chunk["end_line"],
                "text": chunk["text"],
            }
            for score, chunk in results
        ],
    }


@app.get("/ask")
def ask(
    owner: str = Query(..., min_length=1, max_length=100),
    name: str = Query(..., min_length=1, max_length=200),
    q: str = Query(..., min_length=1, max_length=500),
    top_k: int = Query(5, ge=1, le=20),
) -> dict:
    """Answer a question about one indexed repo, with numbered citations."""
    try:
        return answer_question(owner, name, q, top_k=top_k)
    except genai_errors.ServerError as exc:
        raise HTTPException(
            status_code=503,
            detail="Gemini is overloaded right now. Try again in a few minutes.",
        ) from exc
    except genai_errors.ClientError as exc:
        if exc.code == 429:
            raise HTTPException(
                status_code=429,
                detail="Gemini quota is used up. Try again after it resets.",
            ) from exc
        raise HTTPException(status_code=502, detail=f"Gemini error {exc.code}") from exc