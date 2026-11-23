"""Data contracts (PRD Appendix A) plus normalization models."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class Tier(StrEnum):
    DETECTED = "DETECTED"
    REVIEW = "REVIEW"
    NOT_FOUND = "NOT_FOUND"


class MatchType(StrEnum):
    EXACT = "EXACT"
    FUZZY = "FUZZY"
    FUZZY_WEIGHTED = "FUZZY_WEIGHTED"
    AMBIGUOUS_TERM = "AMBIGUOUS_TERM"


class Statement(StrEnum):
    CONTAINS = "CONTAINS"
    MAY_CONTAIN = "MAY_CONTAIN"
    FREE_FROM = "FREE_FROM"


Point = tuple[float, float]


class OcrLine(BaseModel):
    text: str
    box: list[Point] = Field(min_length=4, max_length=4)
    conf: float = Field(ge=0, le=1)


class OcrResult(BaseModel):
    engine: str
    model_name: str
    lib_version: str
    lines: list[OcrLine]
    elapsed_s: float


class Roi(BaseModel):
    lines: list[OcrLine]
    found: bool
    anchors_hit: list[str] = []
    stop_hit: str | None = None


class Evidence(BaseModel):
    category: str
    lexicon_term: str
    matched_text: str
    similarity: float = Field(ge=0, le=1)
    match_type: MatchType
    statement: Statement = Statement.CONTAINS
    tier: Tier
    ocr_conf: float
    boxes: list[list[Point]] = []


class CategoryResult(BaseModel):
    category: str
    display: str
    tier: Tier
    statement: Statement | None = None
    evidences: list[Evidence] = []


class ImageQuality(BaseModel):
    blur_score: float
    brightness: float
    saturated_fraction: float
    warnings: list[str] = []


class AnalysisResult(BaseModel):
    text_lines: list[str]
    roi: Roi
    categories: list[CategoryResult]
    quality: ImageQuality
    warnings: list[str] = []
    meta: dict[str, Any]
    elapsed_s: float
    disclaimer: str


class Phrase(BaseModel):
    """A normalized phrase with mapping back to the OCR lines it came from."""

    text: str
    tokens: list[str]
    token_lines: list[list[int]]
    line_indices: list[int]
    sentence_id: int = 0
    joined_prev: bool = False  # phrase was separated from the previous one by a conjunction


class NormalizedText(BaseModel):
    phrases: list[Phrase]
