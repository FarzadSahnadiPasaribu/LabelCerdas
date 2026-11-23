"""Matching engine: normalized text -> evidence -> per-category results (FR-MATCH-04)."""

from __future__ import annotations

from collections.abc import Sequence

from labelcerdas.config import MatchConfig
from labelcerdas.lexicon import Lexicon, TermEntry
from labelcerdas.match.exact import find_exact
from labelcerdas.match.fuzzy import fuzzy_hits
from labelcerdas.models import (
    CategoryResult,
    Evidence,
    MatchType,
    NormalizedText,
    Point,
    Statement,
    Tier,
)
from labelcerdas.normalize import Normalizer

_RANK = {Tier.NOT_FOUND: 0, Tier.REVIEW: 1, Tier.DETECTED: 2}


def _tier(
    match_type: MatchType,
    sim: float,
    conf: float,
    cfg: MatchConfig,
    ambiguous: bool,
    roi_found: bool,
) -> Tier:
    if ambiguous or conf < cfg.ocr_conf_low:
        return Tier.REVIEW
    tier = Tier.DETECTED
    if match_type in (MatchType.FUZZY, MatchType.FUZZY_WEIGHTED) and sim < cfg.t_high:
        tier = Tier.REVIEW
    if not roi_found and tier is Tier.DETECTED:
        tier = Tier.REVIEW
    return tier


def find_evidence(
    nt: NormalizedText,
    lex: Lexicon,
    cfg: MatchConfig,
    *,
    line_confs: Sequence[float] | None = None,
    line_boxes: Sequence[Sequence[Point]] | None = None,
    roi_found: bool = True,
) -> list[Evidence]:
    from labelcerdas.match.statement import scan_statements

    stmts, cue_mask = scan_statements(nt, lex, cfg.use_statement)
    out: list[Evidence] = []

    def build(
        pi: int, start: int, end: int, entry: TermEntry, sim: float, mtype: MatchType
    ) -> Evidence:
        ph = nt.phrases[pi]
        stmt = stmts[pi][start]
        if (
            cfg.use_statement
            and lex.free_suffix
            and end < len(ph.tokens)
            and ph.tokens[end] == "free"
        ):
            stmt = Statement.FREE_FROM
        lines = sorted({ln for ls in ph.token_lines[start:end] for ln in ls})
        conf = min((line_confs[ln] for ln in lines if line_confs), default=1.0)
        boxes = [list(line_boxes[ln]) for ln in lines if line_boxes]
        tier = _tier(mtype, sim, conf, cfg, entry.ambiguous, roi_found)
        if stmt is Statement.FREE_FROM:
            tier = Tier.NOT_FOUND
        return Evidence(
            category=entry.category,
            lexicon_term=entry.term,
            matched_text=" ".join(ph.tokens[start:end]),
            similarity=min(1.0, max(0.0, sim)),
            match_type=mtype,
            statement=stmt,
            tier=tier,
            ocr_conf=conf,
            boxes=boxes,
        )

    fuzzy_type = MatchType.FUZZY_WEIGHTED if cfg.distance == "weighted" else MatchType.FUZZY
    for pi, ph in enumerate(nt.phrases):
        used = list(cue_mask[pi])
        for span in find_exact(ph.tokens, used, lex, cfg.use_exclusions):
            if span.exclusion:
                continue
            for entry in span.entries:
                mtype = MatchType.AMBIGUOUS_TERM if entry.ambiguous else MatchType.EXACT
                out.append(build(pi, span.start, span.end, entry, 1.0, mtype))
        if not cfg.fuzzy:
            continue
        for ti, tok in enumerate(ph.tokens):
            if used[ti] or len(tok) < cfg.fuzzy_min_len or not tok.isalpha():
                continue
            hits = fuzzy_hits(tok, lex, cfg)
            if not hits:
                continue
            used[ti] = True
            for h in hits:
                if h.entry is not None:
                    out.append(build(pi, ti, ti + 1, h.entry, h.similarity, fuzzy_type))
    return out


def aggregate(evidences: Sequence[Evidence], lex: Lexicon) -> list[CategoryResult]:
    """Always one result per lexicon category, in fixed order. Highest tier wins."""
    results: list[CategoryResult] = []
    for cat in lex.order:
        evs = [e for e in evidences if e.category == cat]
        real = [e for e in evs if e.statement is not Statement.FREE_FROM]
        tier = Tier.NOT_FOUND
        statement: Statement | None = None
        if real:
            tier = max((e.tier for e in real), key=lambda t: _RANK[t])
            top = [e for e in real if e.tier is tier]
            statement = (
                Statement.CONTAINS
                if any(e.statement is Statement.CONTAINS for e in top)
                else Statement.MAY_CONTAIN
            )
        elif evs:
            statement = Statement.FREE_FROM
        results.append(
            CategoryResult(
                category=cat,
                display=lex.display[cat],
                tier=tier,
                statement=statement,
                evidences=evs,
            )
        )
    return results


def screen(
    text: str | Sequence[str],
    lex: Lexicon,
    cfg: MatchConfig,
    *,
    line_confs: Sequence[float] | None = None,
    line_boxes: Sequence[Sequence[Point]] | None = None,
    roi_found: bool = True,
) -> list[CategoryResult]:
    """Normalize + match + aggregate. Pure and OCR-engine independent."""
    norm = Normalizer(lex)
    nt = norm.normalize(text) if isinstance(text, str) else norm.normalize_lines(text)
    evs = find_evidence(
        nt, lex, cfg, line_confs=line_confs, line_boxes=line_boxes, roi_found=roi_found
    )
    return aggregate(evs, lex)
