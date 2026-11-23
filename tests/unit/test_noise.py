from __future__ import annotations

import random

from labelcerdas.config import MatchConfig
from labelcerdas.lexicon import Lexicon
from labelcerdas.match.engine import screen
from labelcerdas.models import Tier
from labelcerdas.noise import corrupt, substitute_first

from .conftest import interesting

_RANK = {Tier.NOT_FOUND: 0, Tier.REVIEW: 1, Tier.DETECTED: 2}


def _terms(lex: Lexicon) -> list[tuple[str, str]]:
    out = []
    for key, entries in lex.index.items():
        if len(key) == 1 and len(key[0]) >= 6 and key[0].isalpha():
            for e in entries:
                if not e.ambiguous:
                    out.append((e.category, key[0]))
    return sorted(set(out))


def test_weighted_recovers_at_least_as_much_as_plain(
    lex: Lexicon, cfg_weighted: MatchConfig, cfg_plain: MatchConfig
) -> None:
    n = w_hit = p_hit = 0
    for cat, term in _terms(lex):
        noisy = substitute_first(term)
        if noisy is None or noisy in lex.vocab:
            continue
        n += 1
        w = interesting(screen(noisy, lex, cfg_weighted)).get(cat)
        p = interesting(screen(noisy, lex, cfg_plain)).get(cat)
        w_hit += bool(w and w.tier is not Tier.NOT_FOUND)
        p_hit += bool(p and p.tier is not Tier.NOT_FOUND)
        if p and p.tier is not Tier.NOT_FOUND:
            assert w and _RANK[w.tier] >= _RANK[p.tier], (noisy, term)
    assert n > 30
    assert w_hit >= p_hit
    assert w_hit / n >= 0.9  # safety: Recall-oriented behaviour under visual noise


def test_noise_is_deterministic_for_seed() -> None:
    a = corrupt("komposisi tepung terigu", random.Random(42), 0.3)
    b = corrupt("komposisi tepung terigu", random.Random(42), 0.3)
    assert a == b
