from __future__ import annotations

from pathlib import Path

import pytest

from labelcerdas.config import MatchConfig, load_match_config
from labelcerdas.lexicon import Lexicon
from labelcerdas.models import CategoryResult, Statement, Tier

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def lex() -> Lexicon:
    return Lexicon.load(ROOT / "data" / "lexicon" / "allergens.yaml")


@pytest.fixture(scope="session")
def cfg_weighted() -> MatchConfig:
    return load_match_config(ROOT / "configs" / "default.yaml")


@pytest.fixture(scope="session")
def cfg_plain(cfg_weighted: MatchConfig) -> MatchConfig:
    return cfg_weighted.model_copy(update={"distance": "plain"})


def interesting(results: list[CategoryResult]) -> dict[str, CategoryResult]:
    """Categories that are not a plain NOT_FOUND (includes FREE_FROM notes)."""
    return {r.category: r for r in results if r.tier is not Tier.NOT_FOUND or r.statement}


__all__ = ["interesting", "Statement", "Tier"]
