"""Configuration models. All thresholds live in configs/*.yaml (FR-MATCH-06)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel


class MatchConfig(BaseModel):
    distance: Literal["plain", "weighted"] = "weighted"
    t: float = 0.80
    t_high: float = 0.90
    t_short: float = 0.90
    t_short_weighted: float = 0.85
    short_len: int = 5
    ocr_conf_low: float = 0.60
    use_statement: bool = True
    use_exclusions: bool = True
    fuzzy: bool = True
    fuzzy_min_len: int = 3


def load_match_config(path: str | Path) -> MatchConfig:
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return MatchConfig.model_validate(data.get("match", {}))
