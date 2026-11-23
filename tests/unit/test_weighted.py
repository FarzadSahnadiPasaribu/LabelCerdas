from __future__ import annotations

import pytest

from labelcerdas.config import MatchConfig
from labelcerdas.match.fuzzy import similarity
from labelcerdas.match.weighted import weighted_distance, weighted_similarity
from labelcerdas.noise import substitute_first


def test_sosu_susu_is_half_cost() -> None:
    assert weighted_distance("sosu", "susu") == 0.5
    assert weighted_similarity("sosu", "susu") == pytest.approx(0.875)


def test_plain_sosu_susu_is_075(cfg_plain: MatchConfig) -> None:
    assert similarity("sosu", "susu", cfg_plain) == pytest.approx(0.75)


@pytest.mark.parametrize(
    ("a", "b", "d"),
    [
        ("", "", 0.0),
        ("abc", "abc", 0.0),
        ("abc", "", 3.0),
        ("kain", "ikan", 2.0),
        ("o", "0", 0.5),
        ("rn", "m", 0.5),
        ("m", "rn", 0.5),
        ("cl", "d", 0.5),
        ("vv", "w", 0.5),
        ("kemiri", "kemlri", 0.5),
        ("abc", "abd", 1.0),
    ],
)
def test_weighted_distance(a: str, b: str, d: float) -> None:
    assert weighted_distance(a, b) == pytest.approx(d)
    assert weighted_distance(b, a) == pytest.approx(d)


def test_weighted_never_exceeds_plain(cfg_plain: MatchConfig) -> None:
    pairs = [("gandum", "gandun"), ("terigu", "terigi"), ("telur", "telar"), ("susu", "sisu")]
    for a, b in pairs:
        assert weighted_similarity(a, b) >= similarity(a, b, cfg_plain) - 1e-12


def test_substitute_first() -> None:
    assert substitute_first("susu") == "sosu" or substitute_first("susu") == "susu"[:1] + "o" + "su"
    assert substitute_first("xyz") is None
