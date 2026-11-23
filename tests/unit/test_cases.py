from __future__ import annotations

import pytest

from labelcerdas.config import MatchConfig
from labelcerdas.lexicon import Lexicon
from labelcerdas.match.engine import screen
from labelcerdas.models import Statement, Tier

from .conftest import interesting

D, R, N = Tier.DETECTED, Tier.REVIEW, Tier.NOT_FOUND
C, M, F = Statement.CONTAINS, Statement.MAY_CONTAIN, Statement.FREE_FROM

# (text, mode, {category: (tier, statement or None)}) ; mode: "both" | "weighted" | "plain"
CASES: list[tuple[str, str, dict[str, tuple[Tier, Statement | None]]]] = [
    # --- Appendix G rows ---
    ("komposisi: tepung terigu, gula, susu bubuk", "both", {"gluten": (D, C), "susu": (D, C)}),
    ("sosu skim", "weighted", {"susu": (R, C)}),
    ("sosu skim", "plain", {}),
    ("sosu", "weighted", {"susu": (R, C)}),
    ("gand um", "both", {"gluten": (D, C)}),
    ("mentega kacang", "both", {"kacang_tanah": (D, C)}),
    ("susu kedelai", "both", {"kedelai": (D, C)}),
    ("mentega kakao", "both", {}),
    ("tepung beras, tepung tapioka", "both", {}),
    ("kacang", "both", {"kacang_tanah": (R, C)}),
    ("lesitin", "both", {"kedelai": (R, C)}),
    ("lesitin kedelai (ins 322)", "both", {"kedelai": (D, C)}),
    ("tidak mengandung susu", "both", {"susu": (N, F)}),
    (
        "dapat mengandung kacang tanah dan gandum",
        "both",
        {"kacang_tanah": (D, M), "gluten": (D, M)},
    ),
    ("may contain traces of milk", "both", {"susu": (D, M)}),
    ("t3pung terigu", "both", {"gluten": (D, C)}),
    ("10 mg/kg, ins 223", "both", {"sulfit": (D, C)}),
    ("terasi, bawang putih", "both", {"krustasea": (D, C)}),
    ("kain", "both", {}),
    ("ikan", "both", {"ikan": (D, C)}),
    ("", "both", {}),
    (
        "soy lecithin, wheat flour, skimmed milk powder",
        "both",
        {"kedelai": (D, C), "gluten": (D, C), "susu": (D, C)},
    ),
    # --- extensions ---
    ("KOMPOSISI: TEPUNG TERIGU, SUSU SKIM", "both", {"gluten": (D, C), "susu": (D, C)}),
    ("casein, whey protein, lactose", "both", {"susu": (D, C)}),
    ("kasein", "both", {"susu": (D, C)}),
    ("laktosa", "both", {"susu": (D, C)}),
    ("mayones", "both", {"telur": (D, C)}),
    ("kecap manis", "both", {"kedelai": (D, C)}),
    ("tempe, tahu", "both", {"kedelai": (D, C)}),
    ("udang", "both", {"krustasea": (D, C)}),
    ("kacang mete, kenari", "both", {"kacang_pohon": (D, C)}),
    ("peanut butter", "both", {"kacang_tanah": (D, C)}),
    ("cocoa butter", "both", {}),
    ("kacang hijau", "both", {}),
    ("santan, minyak kelapa", "both", {}),
    ("coconut milk", "both", {}),
    ("gluten free", "both", {"gluten": (N, F)}),
    ("gluten-free", "both", {"gluten": (N, F)}),
    ("bebas gluten", "both", {"gluten": (N, F)}),
    ("contains: egg, wheat", "both", {"telur": (D, C), "gluten": (D, C)}),
    (
        "diproduksi di fasilitas yang juga mengolah susu dan kedelai",
        "both",
        {"susu": (D, M), "kedelai": (D, M)},
    ),
    ("mengandung susu, dapat mengandung telur", "both", {"susu": (D, C), "telur": (D, M)}),
    ("tanpa pewarna, susu bubuk", "both", {"susu": (D, C)}),
    ("sodium metabisulfite (e223)", "both", {"sulfit": (D, C)}),
    ("ins223", "both", {"sulfit": (D, C)}),
    ("so2", "both", {"sulfit": (D, C)}),
    ("natrium kaseinat", "both", {"susu": (D, C)}),
    ("krimer nabati", "both", {"susu": (R, C)}),
    ("tepung", "both", {"gluten": (R, C)}),
    ("tepung roti", "both", {"gluten": (R, C)}),
    ("wheat\nflour", "both", {"gluten": (D, C)}),
    ("gan-\ndum", "both", {"gluten": (D, C)}),
    ("terigi", "both", {"gluten": (R, C)}),
    ("ikan teri", "both", {"ikan": (D, C)}),
    ("susu\nbubuk", "both", {"susu": (D, C)}),
    ("5% susu, 10% telur", "both", {"susu": (D, C), "telur": (D, C)}),
    ("lecithin (soy)", "both", {"kedelai": (D, C)}),
    ("tanpa susu dan telur", "both", {"susu": (N, F), "telur": (N, F)}),
    (
        "tidak mengandung susu, mengandung telur",
        "both",
        {"susu": (N, F), "telur": (D, C)},
    ),
    ("komposisi: gula, garam, air", "both", {}),
    ("Susu Almond", "both", {"kacang_pohon": (D, C)}),
    ("kemiri", "both", {"kacang_pohon": (R, C)}),
    (
        "Alergen: mengandung gandum. Dapat mengandung susu.",
        "both",
        {"gluten": (D, C), "susu": (D, M)},
    ),
]


@pytest.mark.parametrize(
    ("text", "mode", "expected"), CASES, ids=[f"{i}" for i in range(len(CASES))]
)
def test_case_table(
    lex: Lexicon,
    cfg_weighted: MatchConfig,
    cfg_plain: MatchConfig,
    text: str,
    mode: str,
    expected: dict[str, tuple[Tier, Statement | None]],
) -> None:
    cfgs = {"weighted": [cfg_weighted], "plain": [cfg_plain], "both": [cfg_weighted, cfg_plain]}
    for cfg in cfgs[mode]:
        got = {k: (v.tier, v.statement) for k, v in interesting(screen(text, lex, cfg)).items()}
        assert got == expected, f"{cfg.distance}: {text!r}"


def test_table_has_at_least_40_cases() -> None:
    assert len(CASES) >= 40


def test_always_nine_categories_in_fixed_order(lex: Lexicon, cfg_weighted: MatchConfig) -> None:
    for text in ["", "susu", "gandum, telur"]:
        res = screen(text, lex, cfg_weighted)
        assert [r.category for r in res] == lex.order
        assert len(res) == 9


def test_low_ocr_confidence_downgrades_to_review(lex: Lexicon, cfg_weighted: MatchConfig) -> None:
    res = interesting(screen(["susu"], lex, cfg_weighted, line_confs=[0.3]))
    assert res["susu"].tier is R


def test_roi_not_found_downgrades_to_review(lex: Lexicon, cfg_weighted: MatchConfig) -> None:
    res = interesting(screen("susu", lex, cfg_weighted, roi_found=False))
    assert res["susu"].tier is R


def test_exact_only_ablation(lex: Lexicon, cfg_weighted: MatchConfig) -> None:
    cfg = cfg_weighted.model_copy(update={"fuzzy": False})
    assert interesting(screen("terigi", lex, cfg)) == {}


def test_exclusions_ablation(lex: Lexicon, cfg_weighted: MatchConfig) -> None:
    cfg = cfg_weighted.model_copy(update={"use_exclusions": False})
    assert "susu" in interesting(screen("mentega kakao", lex, cfg))


def test_statement_ablation(lex: Lexicon, cfg_weighted: MatchConfig) -> None:
    cfg = cfg_weighted.model_copy(update={"use_statement": False})
    res = interesting(screen("tidak mengandung susu", lex, cfg))
    assert res["susu"].tier is D and res["susu"].statement is C


def test_evidence_maps_to_lines_and_boxes(lex: Lexicon, cfg_weighted: MatchConfig) -> None:
    box = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    res = interesting(
        screen(
            ["gula", "susu bubuk"], lex, cfg_weighted, line_confs=[0.9, 0.7], line_boxes=[box, box]
        )
    )
    ev = res["susu"].evidences[0]
    assert ev.ocr_conf == pytest.approx(0.7)
    assert ev.boxes == [box]
    assert ev.matched_text == "susu bubuk"


def test_no_forbidden_claims_in_display(lex: Lexicon) -> None:
    for text in lex.display.values():
        low = text.lower()
        assert "bebas alergen" not in low and "aman" not in low.split()
