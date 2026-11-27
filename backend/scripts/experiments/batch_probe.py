"""Probe: find out which input shape returns one embedding per text."""
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

DIM = 768
TEXTS = [
    "title: a.py | text: def add(a, b): return a + b",
    "title: b.py | text: def sub(a, b): return a - b",
    "title: c.py | text: print('hello world')",
]


def count_vectors(client: genai.Client, model: str, contents) -> int:
    """Send contents to the model and return how many vectors came back."""
    result = client.models.embed_content(
        model=model,
        contents=contents,
        config=types.EmbedContentConfig(output_dimensionality=DIM),
    )
    return len(result.embeddings)


def main() -> None:
    client = genai.Client()

    # Each variant is (label, model, contents). We want 3 vectors for 3 texts.
    variants = [
        ("plain list of strings", "gemini-embedding-2", TEXTS),
        (
            "list of Content objects",
            "gemini-embedding-2",
            [types.Content(parts=[types.Part(text=t)]) for t in TEXTS],
        ),
        ("plain list of strings", "gemini-embedding-001", TEXTS),
    ]

    for label, model, contents in variants:
        try:
            n = count_vectors(client, model, contents)
            print(f"{model} | {label}: {n} vectors for {len(TEXTS)} texts")
        except Exception as exc:  # We only want to see which variants fail.
            print(f"{model} | {label}: ERROR {type(exc).__name__}: {str(exc)[:120]}")


if __name__ == "__main__":
    main()