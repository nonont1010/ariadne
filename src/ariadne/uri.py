"""Canonical ECASKP URI minting."""


def mint_uri(kind: str, *parts: str) -> str:
    """Return ``urn:ecaskp:{kind}:{parts joined by :}``."""
    for part in parts:
        if part == "":
            raise ValueError("URI parts must not be empty")
    segments = (kind, *parts)
    return "urn:ecaskp:" + ":".join(segments)