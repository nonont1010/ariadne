"""Canonical ECASKP URI minting."""

import re

ECASKP_CANONICAL_URI_PATTERN = re.compile(r"^urn:ecaskp:[^:]+:.+$")


def mint_uri(kind: str, *parts: str) -> str:
    """Return ``urn:ecaskp:{kind}:{parts joined by :}``."""
    if kind == "":
        raise ValueError("URI kind must not be empty")
    if not parts:
        raise ValueError("URI must include at least one opaque part")
    for part in parts:
        if part == "":
            raise ValueError("URI parts must not be empty")
    segments = (kind, *parts)
    return "urn:ecaskp:" + ":".join(segments)