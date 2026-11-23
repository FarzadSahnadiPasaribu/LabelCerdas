"""Low-level pure text helpers shared by the lexicon and the normalizer."""

from __future__ import annotations

import re
import unicodedata

SEPARATORS = frozenset(",;:.()[]/&")
CONJUNCTIONS = frozenset({"dan", "and", "&"})

# decimals first, then word runs (letters/digits), then single separator characters.
# Hyphens and other symbols are not matched, so they act as token boundaries.
_TOKEN_RE = re.compile(r"\d+(?:[.,]\d+)+|[^\W_]+|[,;:.()\[\]/&]")


def clean(s: str) -> str:
    return unicodedata.normalize("NFKC", s).lower()


def tokenize(s: str) -> list[str]:
    """Tokens of an already-cleaned string: words and separator characters."""
    return _TOKEN_RE.findall(s)


def is_word(tok: str) -> bool:
    return bool(tok) and tok not in SEPARATORS


def norm_term(s: str) -> str:
    """Normalize a lexicon term or cue to the same token form used for OCR text."""
    return " ".join(t for t in tokenize(clean(s)) if is_word(t))
