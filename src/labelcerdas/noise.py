"""OCR noise simulator for tests: visually-motivated character confusions (Appendix C)."""

from __future__ import annotations

import random

# letter <-> letter confusions only (digit confusions are exercised through the normalizer)
CONFUSIONS: dict[str, str] = {
    "o": "u",
    "u": "o",
    "c": "e",
    "e": "c",
    "n": "u",
    "h": "b",
    "a": "o",
    "i": "l",
    "l": "i",
}


def substitute_first(word: str) -> str | None:
    """Replace the first confusable character; None if there is none."""
    for i, ch in enumerate(word):
        if ch in CONFUSIONS:
            return word[:i] + CONFUSIONS[ch] + word[i + 1 :]
    return None


def corrupt(text: str, rng: random.Random, p: float = 0.1) -> str:
    out: list[str] = []
    for ch in text:
        if ch in CONFUSIONS and rng.random() < p:
            out.append(CONFUSIONS[ch])
        else:
            out.append(ch)
    return "".join(out)
