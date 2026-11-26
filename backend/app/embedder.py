"""Embedding helper: turns text into normalized Gemini vectors."""
import math
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

MODEL = "gemini-embedding-2"
DIM = 768

# The free tier allows 100 embedded inputs per minute; stay below it on purpose.
MAX_ITEMS_PER_MINUTE = 80
BATCH_SIZE = 20

MAX_RETRIES = 5
RETRYABLE_CODES = {429, 500, 503}
RATE_LIMIT_WAIT_SECONDS = 60

_client: genai.Client | None = None
_next_allowed = 0.0  # monotonic clock time before which the next batch must not be sent


def _get_client() -> genai.Client:
    """Create the Gemini client once and reuse it."""
    global _client
    if _client is None:
        _client = genai.Client()
    return _client


def format_document(title: str, text: str) -> str:
    """Wrap a chunk in the document format that gemini-embedding-2 expects."""
    return f"title: {title} | text: {text}"


def _normalize(vector: list[float]) -> list[float]:
    """Scale a vector to length 1 so cosine similarity equals a dot product."""
    length = math.sqrt(sum(x * x for x in vector))
    if length == 0:
        return vector
    return [x / length for x in vector]


def _wait_for_rate_limit(item_count: int) -> None:
    """Sleep if needed so the average speed stays under MAX_ITEMS_PER_MINUTE."""
    global _next_allowed
    now = time.monotonic()
    if now < _next_allowed:
        time.sleep(_next_allowed - now)
        now = _next_allowed
    _next_allowed = now + 60 * item_count / MAX_ITEMS_PER_MINUTE


def _is_daily_quota_error(exc: errors.APIError) -> bool:
    """True when the free-tier DAILY limit is hit. Retrying within minutes cannot help."""
    return exc.code == 429 and "per day" in str(exc).lower()


def _call_with_retry(contents: list[types.Content]):
    """Call the embedding API, retrying on per-minute limits and server hiccups."""
    for attempt in range(MAX_RETRIES):
        _wait_for_rate_limit(len(contents))
        try:
            return _get_client().models.embed_content(
                model=MODEL,
                contents=contents,
                config=types.EmbedContentConfig(output_dimensionality=DIM),
            )
        except errors.APIError as exc:
            if _is_daily_quota_error(exc):
                raise RuntimeError(
                    "Daily free-tier embedding quota is used up. Saved progress is kept; "
                    "run the indexer again after the quota resets."
                ) from exc

            is_last_attempt = attempt == MAX_RETRIES - 1
            if exc.code not in RETRYABLE_CODES or is_last_attempt:
                raise
            if exc.code == 429:
                print(f"  Rate limited, waiting {RATE_LIMIT_WAIT_SECONDS}s...")
                time.sleep(RATE_LIMIT_WAIT_SECONDS)
            else:
                time.sleep(2**attempt)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed many texts. Returns one normalized vector per text, in order."""
    vectors: list[list[float]] = []

    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]

        # One Content object per text, otherwise the model merges them into one vector.
        contents = [types.Content(parts=[types.Part(text=t)]) for t in batch]
        result = _call_with_retry(contents)
        batch_vectors = [list(e.values) for e in result.embeddings]

        if len(batch_vectors) != len(batch):
            raise ValueError(f"Expected {len(batch)} vectors, got {len(batch_vectors)}")
        for vector in batch_vectors:
            if len(vector) != DIM:
                raise ValueError(f"Expected {DIM} dimensions, got {len(vector)}")

        vectors.extend(_normalize(v) for v in batch_vectors)

    return vectors


def embed_query(question: str) -> list[float]:
    """Embed a search question. Questions use a different prefix than documents."""
    text = f"task: search result | query: {question}"
    contents = [types.Content(parts=[types.Part(text=text)])]
    result = _call_with_retry(contents)
    return _normalize(list(result.embeddings[0].values))