"""Exact matching with longest-match-wins and exclusion consumption (FR-MATCH-01)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labelcerdas.lexicon import Lexicon, TermEntry


@dataclass(frozen=True)
class ExactSpan:
    start: int
    end: int  # exclusive
    entries: tuple[TermEntry, ...]
    exclusion: bool


def find_exact(
    tokens: Sequence[str], used: list[bool], lex: Lexicon, use_exclusions: bool
) -> list[ExactSpan]:
    """Find non-overlapping spans, longest first. Marks consumed tokens in `used`."""
    spans: list[ExactSpan] = []
    n_tok = len(tokens)
    for n in range(min(lex.max_n, n_tok), 0, -1):
        for start in range(0, n_tok - n + 1):
            if any(used[start : start + n]):
                continue
            key = tuple(tokens[start : start + n])
            if use_exclusions and key in lex.exclusions:
                spans.append(ExactSpan(start, start + n, (), True))
            elif key in lex.index:
                spans.append(ExactSpan(start, start + n, tuple(lex.index[key]), False))
            else:
                continue
            for k in range(start, start + n):
                used[k] = True
    spans.sort(key=lambda s: s.start)
    return spans
