import pytest

from app.vectors import bytes_to_vector, input_hash, vector_to_bytes


def test_vector_roundtrip_keeps_values():
    original = [0.5, -0.25, 0.125, 1.0]
    restored = bytes_to_vector(vector_to_bytes(original))
    assert restored == pytest.approx(original, abs=1e-6)


def test_vector_uses_four_bytes_per_number():
    assert len(vector_to_bytes([0.1] * 768)) == 768 * 4


def test_bad_blob_length_is_rejected():
    with pytest.raises(ValueError):
        bytes_to_vector(b"123")


def test_input_hash_is_stable_but_sensitive():
    assert input_hash("abc") == input_hash("abc")
    assert input_hash("abc") != input_hash("abd")