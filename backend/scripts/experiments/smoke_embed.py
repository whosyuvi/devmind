"""Smoke test: confirm the Gemini embedding API works and check vector size."""
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load variables from the .env file (searched in this folder and its parents).
load_dotenv()

MODEL = "gemini-embedding-2"
DIM = 768


def main() -> None:
    if not os.getenv("GEMINI_API_KEY"):
        raise SystemExit("GEMINI_API_KEY is not set (check your .env file)")

    # The client reads GEMINI_API_KEY from the environment.
    client = genai.Client()

    # Document format for gemini-embedding-2: "title: ... | text: ..."
    texts = [
        "title: chunker.py | text: def split_text(text): return text.split()",
        "title: db.py | text: engine = create_engine('sqlite:///devmind.db')",
    ]

    result = client.models.embed_content(
        model=MODEL,
        contents=texts,
        config=types.EmbedContentConfig(output_dimensionality=DIM),
    )

    print("vectors:", len(result.embeddings))
    print("dim:", len(result.embeddings[0].values))
    print("first 5:", result.embeddings[0].values[:5])


if __name__ == "__main__":
    main()