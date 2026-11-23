"""Allergen lexicon: YAML loading, schema validation, indexes, and `lexicon check`."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from labelcerdas.models import Statement
from labelcerdas.text import norm_term

DEFAULT_LEXICON_PATH = Path(__file__).resolve().parents[2] / "data" / "lexicon" / "allergens.yaml"


class CategorySpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display: str
    terms: list[str]
    ambiguous: list[str] = []
    note: str | None = None


class CuesSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    may_contain: list[str] = []
    free_from: list[str] = []
    contains: list[str] = []


class LexiconFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: str
    meta: dict[str, Any] = {}
    categories: dict[str, CategorySpec]
    exclusions: list[str] = []
    cues: CuesSpec = CuesSpec()


class TermEntry(NamedTuple):
    category: str
    term: str
    ambiguous: bool


class Lexicon:
    def __init__(self, spec: LexiconFile) -> None:
        self.version = spec.version
        self.order: list[str] = list(spec.categories)
        self.display: dict[str, str] = {k: v.display for k, v in spec.categories.items()}
        self.notes: dict[str, str] = {k: v.note for k, v in spec.categories.items() if v.note}
        self.index: dict[tuple[str, ...], list[TermEntry]] = {}
        for cat, cs in spec.categories.items():
            for amb, items in ((False, cs.terms), (True, cs.ambiguous)):
                for raw in items:
                    norm = norm_term(raw)
                    if not norm:
                        continue
                    entry = TermEntry(cat, norm, amb)
                    bucket = self.index.setdefault(tuple(norm.split()), [])
                    if entry not in bucket:
                        bucket.append(entry)
        self.exclusions: set[tuple[str, ...]] = {
            tuple(n.split()) for n in (norm_term(e) for e in spec.exclusions) if n
        }
        self.max_n: int = max([len(k) for k in [*self.index, *self.exclusions]] or [1])
        words: set[str] = set()
        for key in [*self.index, *self.exclusions]:
            words.update(key)
        self.vocab: frozenset[str] = frozenset(words)
        # single-token entries for fuzzy matching; entry=None marks an exclusion
        self.single: list[tuple[str, TermEntry | None]] = []
        for key, entries in self.index.items():
            if len(key) == 1:
                self.single.extend((key[0], e) for e in entries)
        for key in self.exclusions:
            if len(key) == 1:
                self.single.append((key[0], None))
        # cues
        raw_cues = {
            Statement.MAY_CONTAIN: spec.cues.may_contain,
            Statement.FREE_FROM: spec.cues.free_from,
            Statement.CONTAINS: spec.cues.contains,
        }
        self.free_suffix = False
        cues: list[tuple[tuple[str, ...], Statement]] = []
        for stmt, items in raw_cues.items():
            for raw in items:
                tup = tuple(norm_term(raw).split())
                if not tup:
                    continue
                if stmt is Statement.FREE_FROM and tup[-1] == "free" and tup[0] != "free":
                    self.free_suffix = True  # "-free" / "gluten free": suffix rule
                    continue
                if stmt is Statement.FREE_FROM and tup == ("free",):
                    self.free_suffix = True
                    continue
                cues.append((tup, stmt))
        cues.sort(key=lambda c: -len(c[0]))
        self.cues: list[tuple[tuple[str, ...], Statement]] = cues
        self.max_cue_n: int = max([len(c[0]) for c in cues] or [1])

    @classmethod
    def load(cls, path: str | Path | None = None) -> Lexicon:
        p = Path(path) if path else DEFAULT_LEXICON_PATH
        with open(p, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
        return cls(LexiconFile.model_validate(raw))


@dataclass
class CheckReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    coverage: dict[str, dict[str, int]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def check_lexicon(path: str | Path | None = None) -> CheckReport:
    """FR-LEX-04: validate schema, empties, normalization, and unintended duplicates."""
    report = CheckReport()
    p = Path(path) if path else DEFAULT_LEXICON_PATH
    try:
        with open(p, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
        spec = LexiconFile.model_validate(raw)
    except (OSError, yaml.YAMLError, ValidationError) as exc:
        report.errors.append(f"cannot load lexicon: {exc}")
        return report

    seen: dict[str, list[tuple[str, str]]] = {}
    raw_forms: dict[str, list[str]] = {}
    for cat, cs in spec.categories.items():
        report.coverage[cat] = {"terms": len(cs.terms), "ambiguous": len(cs.ambiguous)}
        if not cs.terms:
            report.errors.append(f"{cat}: no terms")
        for kind, items in (("terms", cs.terms), ("ambiguous", cs.ambiguous)):
            for t in items:
                if not isinstance(t, str) or not t.strip():
                    report.errors.append(f"{cat}.{kind}: empty term {t!r}")
                    continue
                if t != t.lower().strip() or "  " in t:
                    report.errors.append(f"{cat}.{kind}: not lowercase/trimmed: {t!r}")
                norm = norm_term(t)
                if not norm:
                    report.errors.append(f"{cat}.{kind}: empty after normalization: {t!r}")
                    continue
                seen.setdefault(norm, []).append((cat, kind))
                raw_forms.setdefault(norm, []).append(t)
    for norm, where in seen.items():
        if len(set(where)) < len(where):
            raws = raw_forms[norm]
            if len(set(raws)) < len(raws):
                report.errors.append(f"duplicate term within same list: {norm!r} in {where}")
            else:
                report.warnings.append(f"spelling variants normalize to the same term: {raws}")
        elif len({w[0] for w in where}) > 1:
            report.errors.append(f"term in multiple categories: {norm!r} in {where}")
        elif len(where) > 1:
            report.errors.append(f"term in both terms and ambiguous: {norm!r} in {where}")
    for e in spec.exclusions:
        n = norm_term(e)
        if not n:
            report.errors.append(f"exclusions: empty term {e!r}")
        elif n in seen:
            report.errors.append(f"exclusion collides with allergen term: {n!r}")
    return report
