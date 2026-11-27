from app import answer
from app.answer import Source, build_prompt


def test_prompt_contains_numbered_sources_and_question():
    sources = [Source(1, "src/a.py", 1, 5, "def a(): pass")]
    prompt = build_prompt("What is a?", sources)

    assert "[1] src/a.py (lines 1-5)" in prompt
    assert "def a(): pass" in prompt
    assert "QUESTION: What is a?" in prompt


def test_no_sources_returns_message_without_calling_gemini(monkeypatch):
    monkeypatch.setattr(answer, "search_repo", lambda *args, **kwargs: ([], 0))

    result = answer.answer_question("pallets", "click", "anything")

    assert result["sources"] == []
    assert "No matching sources" in result["answer"]