"""Helpers to store embedding vectors in SQLite and to fingerprint embedding inputs."""
import hashlib
import struct

FLOAT_SIZE = 4  # bytes per float32 number


def vector_to_bytes(vector: list[float]) -> bytes:
    """Pack a vector into little-endian float32 bytes for a BLOB column."""
    return struct.pack(f"<{len(vector)}f", *vector)


def bytes_to_vector(blob: bytes) -> list[float]:
    """Unpack bytes created by vector_to_bytes back into a list of floats."""
    if len(blob) % FLOAT_SIZE != 0:
        raise ValueError(f"Blob length {len(blob)} is not a multiple of {FLOAT_SIZE}")
    count = len(blob) // FLOAT_SIZE
    return list(struct.unpack(f"<{count}f", blob))


def input_hash(text: str) -> str:
    """Fingerprint of the exact text that is sent to the embedding model."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()