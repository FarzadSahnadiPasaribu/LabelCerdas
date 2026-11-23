"""Configuration models. All thresholds live in configs/*.yaml (FR-MATCH-06)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = REPO_ROOT / "configs" / "default.yaml"
PREPROC_DIR = REPO_ROOT / "configs" / "preproc"

PREPROC_ALIASES: dict[str, str] = {
    "A": "A_none",
    "B": "B_gray_otsu",
    "C": "C_gray_adaptive",
    "D": "D_clahe_deglare_deskew",
    "E": "E_best",
}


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


class QualityConfig(BaseModel):
    blur_min: float = 100.0  # Laplacian variance below this -> blur warning
    dark_max: float = 60.0  # mean gray below this -> dark warning
    saturated_level: int = 250
    saturated_max: float = 0.05  # fraction of saturated pixels above this -> glare warning


class AppConfig(BaseModel):
    engine: Literal["paddle", "paddleocr", "easyocr"] = "paddle"
    preproc: str = "D_clahe_deglare_deskew"
    max_side: int = 2000
    match: MatchConfig = MatchConfig()
    quality: QualityConfig = QualityConfig()


def load_app_config(path: str | Path | None = None) -> AppConfig:
    p = Path(path) if path else DEFAULT_CONFIG_PATH
    with open(p, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return AppConfig.model_validate(data)


def load_match_config(path: str | Path) -> MatchConfig:
    return load_app_config(path).match


def load_quality_config(path: str | Path) -> QualityConfig:
    return load_app_config(path).quality


def resolve_preproc_path(spec: str | Path, preproc_dir: Path | None = None) -> Path:
    """Resolve 'A'..'E', config stem, or explicit YAML file path."""
    p = Path(spec)
    if p.exists():
        return p
    base = preproc_dir or PREPROC_DIR
    name = PREPROC_ALIASES.get(str(spec).upper(), str(spec))
    candidate = base / (name if name.endswith(".yaml") else f"{name}.yaml")
    if candidate.exists():
        return candidate
    raise FileNotFoundError(f"Konfigurasi pra-pengolahan tidak ditemukan: {spec}")
