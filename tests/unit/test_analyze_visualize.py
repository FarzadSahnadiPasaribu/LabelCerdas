"""Tests for Analyzer facade, visualization highlights, and `labelcerdas analyze` CLI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest
from typer.testing import CliRunner

from labelcerdas.analyze import Analyzer
from labelcerdas.cli import app
from labelcerdas.constants import (
    DISCLAIMER_TEXT,
    EMPTY_TEXT_WARNING,
    LOW_OCR_CONF_WARNING,
    NO_ALLERGEN_MESSAGE,
    ROI_NOT_FOUND_WARNING,
)
from labelcerdas.models import AnalysisResult, OcrLine, OcrResult, Statement, Tier
from labelcerdas.preprocess import PreprocConfig
from labelcerdas.visualize import draw_highlights


class StubOcrEngine:
    name = "stub"
    model_name = "stub-latin-v1"
    lib_version = "0.1"

    def __init__(self, lines: list[OcrLine]) -> None:
        self._lines = lines

    def run(self, image: np.ndarray) -> OcrResult:
        return OcrResult(
            engine=self.name,
            model_name=self.model_name,
            lib_version=self.lib_version,
            lines=self._lines,
            elapsed_s=0.005,
        )


def _line(text: str, x0: float, y0: float, x1: float, y1: float, conf: float = 0.95) -> OcrLine:
    return OcrLine(text=text, box=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], conf=conf)


def _sharp_image() -> np.ndarray:
    rng = np.random.default_rng(7)
    return rng.integers(60, 200, (240, 480, 3), dtype=np.uint8)


def test_analyzer_end_to_end_with_sulfit_note_and_may_contain() -> None:
    lines = [
        _line("Komposisi: tepung terigu, gula, ins 223", 10, 20, 420, 45, 0.95),
        _line("Dapat mengandung kacang tanah.", 10, 60, 340, 85, 0.92),
        _line("Informasi Nilai Gizi: Energi 100 kkal", 10, 120, 380, 145, 0.99),
    ]
    analyzer = Analyzer(StubOcrEngine(lines), preproc_config=PreprocConfig(name="A_none"))
    res, vis_base = analyzer.analyze_with_image(_sharp_image())

    assert res.roi.found is True
    assert len(res.categories) == 9
    assert res.disclaimer == DISCLAIMER_TEXT
    by_cat = {c.category: c for c in res.categories}
    assert by_cat["gluten"].tier is Tier.DETECTED
    assert by_cat["sulfit"].tier is Tier.DETECTED
    assert by_cat["kacang_tanah"].tier is Tier.DETECTED
    assert by_cat["kacang_tanah"].statement is Statement.MAY_CONTAIN
    assert any("Ambang kadar" in w for w in res.warnings)
    assert res.meta["engine"] == "stub"
    assert res.meta["model_name"] == "stub-latin-v1"
    assert "git_commit" in res.meta

    # Highlight rendering works without mutating input
    before = vis_base.copy()
    rendered = draw_highlights(vis_base, res)
    assert np.array_equal(vis_base, before)
    assert rendered.shape == (vis_base.shape[0] + 34, vis_base.shape[1], 3)
    assert not np.array_equal(rendered[: vis_base.shape[0]], vis_base)


def test_analyzer_empty_ocr_appendix_g_18() -> None:
    analyzer = Analyzer(StubOcrEngine([]), preproc_config=PreprocConfig(name="A_none"))
    res = analyzer.analyze(_sharp_image())
    assert all(c.tier is Tier.NOT_FOUND for c in res.categories)
    assert EMPTY_TEXT_WARNING in res.warnings
    assert res.disclaimer == DISCLAIMER_TEXT


def test_analyzer_no_roi_anchor_appendix_g_19() -> None:
    lines = [_line("tepung terigu, susu bubuk", 10, 20, 300, 45, 0.95)]
    analyzer = Analyzer(StubOcrEngine(lines), preproc_config=PreprocConfig(name="A_none"))
    res = analyzer.analyze(_sharp_image())
    assert res.roi.found is False
    assert ROI_NOT_FOUND_WARNING in res.warnings
    by_cat = {c.category: c for c in res.categories}
    assert by_cat["gluten"].tier is Tier.REVIEW
    assert by_cat["susu"].tier is Tier.REVIEW


def test_analyzer_low_ocr_conf_warns_and_reviews() -> None:
    lines = [_line("Komposisi: susu bubuk", 10, 20, 260, 45, 0.35)]
    analyzer = Analyzer(StubOcrEngine(lines), preproc_config=PreprocConfig(name="A_none"))
    res = analyzer.analyze(_sharp_image())
    assert LOW_OCR_CONF_WARNING in res.warnings
    by_cat = {c.category: c for c in res.categories}
    assert by_cat["susu"].tier is Tier.REVIEW


def test_format_box_label_combines_multiple_allergens_on_same_box() -> None:
    from labelcerdas.visualize import format_box_label

    lines = [_line("Komposisi: tepung terigu, susu bubuk, lesitin", 10, 20, 420, 45, 0.95)]
    res = Analyzer(StubOcrEngine(lines), preproc_config=PreprocConfig(name="A_none")).analyze(
        _sharp_image()
    )
    evs = [ev for c in res.categories for ev in c.evidences if ev.tier is not Tier.NOT_FOUND]
    label = format_box_label(evs)
    assert "susu" in label and "gluten" in label and "kedelai" in label
    assert "[!] TERDETEKSI" in label and "[?] PERLU DICEK" in label


def test_draw_highlights_no_findings_still_adds_legend() -> None:
    lines = [_line("Komposisi: air, gula, garam", 10, 20, 260, 45, 0.95)]
    analyzer = Analyzer(StubOcrEngine(lines), preproc_config=PreprocConfig(name="A_none"))
    res, vis_base = analyzer.analyze_with_image(_sharp_image())
    rendered = draw_highlights(vis_base, res)
    assert rendered.shape == (vis_base.shape[0] + 34, vis_base.shape[1], 3)


def test_cli_analyze_json_and_vis(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    img_path = tmp_path / "label.png"
    cv2.imwrite(str(img_path), _sharp_image())
    out_json = tmp_path / "out.json"
    out_vis = tmp_path / "vis.png"

    fake = StubOcrEngine([_line("Komposisi: susu bubuk, gula", 10, 20, 300, 45, 0.95)])
    monkeypatch.setattr("labelcerdas.ocr.create_engine", lambda _name, **_kw: fake)

    res = CliRunner().invoke(
        app,
        [
            "analyze",
            str(img_path),
            "--engine",
            "paddle",
            "--preproc",
            "A",
            "--out",
            str(out_json),
            "--vis",
            str(out_vis),
        ],
    )
    assert res.exit_code == 0, res.stdout
    assert "[!] TERDETEKSI" in res.stdout
    assert DISCLAIMER_TEXT in res.stdout
    loaded = AnalysisResult.model_validate(json.loads(out_json.read_text(encoding="utf-8")))
    assert loaded.disclaimer == DISCLAIMER_TEXT
    assert out_vis.exists() and out_vis.stat().st_size > 0


def test_cli_analyze_no_allergens_prints_s1_message(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    img_path = tmp_path / "clean.png"
    cv2.imwrite(str(img_path), _sharp_image())
    fake = StubOcrEngine([_line("Komposisi: air, gula, garam", 10, 20, 300, 45, 0.95)])
    monkeypatch.setattr("labelcerdas.ocr.create_engine", lambda _name, **_kw: fake)

    res = CliRunner().invoke(app, ["analyze", str(img_path), "--preproc", "A"])
    assert res.exit_code == 0
    assert NO_ALLERGEN_MESSAGE in res.stdout
    assert DISCLAIMER_TEXT in res.stdout


def test_cli_analyze_bad_file_gives_indonesian_error(tmp_path: Path) -> None:
    bad = tmp_path / "corrupt.png"
    bad.write_bytes(b"not an image")
    res = CliRunner().invoke(app, ["analyze", str(bad), "--preproc", "A"])
    assert res.exit_code == 1
    combined: str = res.stdout + (res.stderr if hasattr(res, "stderr") else "")
    assert "GALAT:" in combined
    assert "Traceback" not in combined


def test_cli_analyze_unknown_preproc_gives_error(tmp_path: Path) -> None:
    img_path = tmp_path / "ok.png"
    cv2.imwrite(str(img_path), _sharp_image())
    res: Any = CliRunner().invoke(app, ["analyze", str(img_path), "--preproc", "NONEXISTENT"])
    assert res.exit_code == 1
