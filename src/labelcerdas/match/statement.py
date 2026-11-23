"""Statement classification: CONTAINS / MAY_CONTAIN / FREE_FROM (FR-STMT).

Scope rules (assumptions recorded in docs/DECISIONS.md):
- MAY_CONTAIN and CONTAINS cues stay active until the next cue or the end of the sentence ('.').
- FREE_FROM is deliberately narrow (favours Recall, PRD S2): it covers the rest of the cue's
  phrase and phrases chained only by a conjunction (dan/and/&). A comma ends its scope.
- A trailing "free" token ("gluten free", "gluten-free") makes the preceding match FREE_FROM
  (handled by the matcher via `Lexicon.free_suffix`).
"""

from __future__ import annotations

from labelcerdas.lexicon import Lexicon
from labelcerdas.models import NormalizedText, Statement


def scan_statements(
    nt: NormalizedText, lex: Lexicon, enabled: bool
) -> tuple[list[list[Statement]], list[list[bool]]]:
    """Per phrase and token: the statement in effect, and a mask of tokens that are cue words."""
    stmts: list[list[Statement]] = []
    masks: list[list[bool]] = []
    state = Statement.CONTAINS
    free_active = False
    prev_sentence = -1
    for ph in nt.phrases:
        toks = ph.tokens
        if not enabled:
            stmts.append([Statement.CONTAINS] * len(toks))
            masks.append([False] * len(toks))
            continue
        if ph.sentence_id != prev_sentence:
            state = Statement.CONTAINS
            free_active = False
            prev_sentence = ph.sentence_id
        elif not ph.joined_prev:
            free_active = False
        row: list[Statement] = []
        mask: list[bool] = []
        i = 0
        while i < len(toks):
            hit: tuple[tuple[str, ...], Statement] | None = None
            for cue, stmt in lex.cues:
                if tuple(toks[i : i + len(cue)]) == cue:
                    hit = (cue, stmt)
                    break
            if hit is None:
                row.append(Statement.FREE_FROM if free_active else state)
                mask.append(False)
                i += 1
                continue
            cue, stmt = hit
            if stmt is Statement.FREE_FROM:
                free_active = True
            else:
                free_active = False
                state = stmt
            for _ in cue:
                row.append(Statement.FREE_FROM if free_active else state)
                mask.append(True)
            i += len(cue)
        stmts.append(row)
        masks.append(mask)
    return stmts, masks
