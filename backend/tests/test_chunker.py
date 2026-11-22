import pytest

from app.chunker import chunk_text


def make_text(n: int) -> str:
    return "\n".join(f"line{i}" for i in range(1, n + 1))


def test_line_numbers_are_correct():
    chunks = chunk_text("a.py", make_text(25), chunk_lines=10, overlap=2)
    ranges = [(c["start_line"], c["end_line"]) for c in chunks]
    assert ranges == [(1, 10), (9, 18), (17, 25)]


def test_overlap_repeats_last_lines():
    chunks = chunk_text("a.py", make_text(25), chunk_lines=10, overlap=2)
    # chunk 1 ends at line10, so chunk 2 must start 2 lines earlier: line9
    assert chunks[1]["text"].splitlines()[0] == "line9"


def test_short_file_gives_one_chunk():
    chunks = chunk_text("a.py", "a\nb\nc")
    assert len(chunks) == 1
    assert (chunks[0]["start_line"], chunks[0]["end_line"]) == (1, 3)


def test_blank_only_file_gives_no_chunks():
    assert chunk_text("a.py", "\n\n\n") == []


def test_same_text_same_hash_different_text_different_hash():
    a = chunk_text("a.py", "hello")[0]["content_hash"]
    b = chunk_text("b.py", "hello")[0]["content_hash"]
    c = chunk_text("a.py", "world")[0]["content_hash"]
    assert a == b
    assert a != c


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValueError):
        chunk_text("a.py", "hello", chunk_lines=5, overlap=5)