"""Verify frozen Python source bytes after a Git LF checkout."""

from hashlib import sha256


def source_matches(source: bytes, expected: str) -> bool:
    # Some frozen Python sources were hashed on Windows before Git enforced LF.
    # Reconstruct only that byte representation, never strip or reformat code.
    return sha256(source).hexdigest() == expected or (
        b"\r" not in source and sha256(source.replace(b"\n", b"\r\n")).hexdigest() == expected
    )
