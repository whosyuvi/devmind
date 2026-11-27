# DevMind

Ask questions about any public GitHub repository and get answers with exact file and line citations.

DevMind downloads a repo, splits its code and docs into chunks, embeds them with Gemini, and uses semantic search to find the most relevant pieces. Gemini then writes an answer that cites only those pieces.

## Features

- Clone a GitHub repo and index its eligible code and docs
- Split files into chunks that keep their file path and line numbers
- Store chunks in SQLite; re-indexing never creates duplicates
- Create Gemini embeddings only for chunks that do not have one yet
- Semantic search over chunks (`GET /search`)
- Answers with numbered citations that point to real file and line ranges (`GET /ask`)
- 18 automated tests that run without calling Gemini

## How it works

```
GitHub repo
   │  clone + filter files
   ▼
chunker  ──►  SQLite (chunks)
                 │
                 │  embed only missing chunks (Gemini)
                 ▼
            SQLite (embeddings)
                 │
question ──► embed query ──► top-k by dot product ──► Gemini answer with [n] citations
```

## Tech stack

Python 3.15, FastAPI, SQLAlchemy with SQLite, Google Gemini (`gemini-embedding-2` for vectors, `gemini-3.6-flash` for answers), pytest.

## Setup

1. Create and activate a virtual environment (Windows PowerShell):

   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Create `backend/.env` with your Gemini API key (get one from Google AI Studio). Never commit this file:

   ```
   GEMINI_API_KEY=your-key-here
   ```

3. Index a repository (first run downloads it and creates embeddings; re-runs skip finished work):

   ```powershell
   python -m app.indexer https://github.com/pallets/click
   ```

4. Start the server:

   ```powershell
   uvicorn app.main:app --reload
   ```

   Then open http://127.0.0.1:8000/docs and try `GET /ask`.

## Example

Question: *How are command line options parsed?*

```
Based on the provided sources, command line option parsing in Click works as follows:

* Click's parser in src/click/parser.py was originally adapted from the standard library's optparse module [1].
* Click derives an option's name from its declaration with the longest prefix [5].
* Options can receive values from environment variables via the envvar parameter [2].

Sources:
[1] src/click/parser.py:1-40
[2] docs/options.md:631-670
[5] docs/parameters.md:71-77
```

## Testing

```powershell
cd backend
python -m pytest
```

## Design decisions

- **Embeddings keyed by a hash of the exact input text**, not by chunk ID. Chunk IDs change on every re-index; the text fingerprint does not, so re-indexing does not call the API again.
- **Checkpointing:** vectors are saved in batches of 100, so a quota error mid-run loses nothing.
- **Rate-limit aware:** requests are paced to stay under the free-tier per-minute limit. A daily quota error stops the run immediately instead of retrying.
- **Grounded answers:** the prompt allows only the numbered sources, and every claim is expected to carry a citation.
- **Layered code:** embedder (Gemini), store (database), indexer (orchestration), search, answer, API. Each layer is tested separately.

## Limitations

- Search loads all vectors for a repo into memory and compares them one by one. Fine for small repos, slow for very large ones.
- Free-tier Gemini limits (100 requests per minute, 1000 per day) mean large repos take several days to index.
- The answer model is sometimes overloaded (HTTP 503). The API retries and then returns a clear error.
- Only one repository is wired into the demo scripts. The API accepts any indexed `owner` and `name`.

## Roadmap

- Frontend page for entering a repo URL and question
- `POST /index` endpoint for indexing over HTTP
- Vector index (e.g. FAISS) for faster search on large repos