"""Fuzzy matching of single tokens against single-token lexicon entries (FR-MATCH-02/03)."""

from __future__ import annotations

from dataclasses import dataclass

from rapidfuzz.distance import Levenshtein

from labelcerdas.config import MatchConfig
from labelcerdas.lexicon import Lexicon, TermEntry
from labelcerdas.match.weighted import weighted_similarity

_LEN_WINDOW = 2


@dataclass(frozen=True)
class FuzzyHit:
    entry: TermEntry | None  # None = an exclusion term
    term: str
    similarity: float


def similarity(a: str, b: str, cfg: MatchConfig) -> float:
    if cfg.distance == "weighted":
        return weighted_similarity(a, b)
    return float(Levenshtein.normalized_similarity(a, b))


def threshold_for(term: str, cfg: MatchConfig) -> float:
    if len(term) < cfg.short_len:
        return cfg.t_short_weighted if cfg.distance == "weighted" else cfg.t_short
    return cfg.t


def fuzzy_hits(token: str, lex: Lexicon, cfg: MatchConfig) -> list[FuzzyHit]:
    """Best-scoring entries (all ties) above their threshold; terms beat exclusions on ties."""
    best = 0.0
    hits: list[FuzzyHit] = []
    for term, entry in lex.single:
        if abs(len(term) - len(token)) > _LEN_WINDOW or term == token:
            continue
        sim = similarity(token, term, cfg)
        if sim < threshold_for(term, cfg):
            continue
        if sim > best + 1e-12:
            best = sim
            hits = [FuzzyHit(entry, term, sim)]
        elif abs(sim - best) <= 1e-12:
            hits.append(FuzzyHit(entry, term, sim))
    if any(h.entry is not None for h in hits):
        hits = [h for h in hits if h.entry is not None]
    return hits
