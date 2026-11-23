"""Golden tests for >= 6 synthetic label layouts (PRD FR-ROI AC)."""

from __future__ import annotations

from labelcerdas.models import OcrLine, OcrResult
from labelcerdas.roi import order_reading, segment_roi


def _line(text: str, x0: float, y0: float, x1: float, y1: float, conf: float = 0.95) -> OcrLine:
    return OcrLine(
        text=text,
        box=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
        conf=conf,
    )


def _ocr(lines: list[OcrLine]) -> OcrResult:
    return OcrResult(
        engine="fake", model_name="fake", lib_version="0.0", lines=lines, elapsed_s=0.01
    )


def test_layout_1_ingredients_in_middle() -> None:
    ocr = _ocr(
        [
            _line("BISKUIT COKELAT ENAK", 20, 10, 300, 35),
            _line("Berat Bersih 100g", 20, 40, 200, 60),
            _line("Komposisi: tepung terigu, gula,", 20, 80, 320, 100),
            _line("susu bubuk, lemak nabati, garam.", 20, 105, 320, 125),
            _line("Informasi Nilai Gizi", 20, 145, 220, 165),
            _line("Energi Total 150 kkal", 20, 170, 220, 190),
            _line("BPOM RI MD 235610012345", 20, 200, 260, 220),
        ]
    )
    roi = segment_roi(ocr)
    assert roi.found is True
    assert "komposisi" in roi.anchors_hit
    assert roi.stop_hit == "informasi nilai gizi"
    assert [ln.text for ln in roi.lines] == [
        "Komposisi: tepung terigu, gula,",
        "susu bubuk, lemak nabati, garam.",
    ]


def test_layout_2_ingredients_at_bottom() -> None:
    ocr = _ocr(
        [
            _line("Nutrition Facts", 10, 10, 200, 30),
            _line("Calories 200", 10, 35, 160, 55),
            _line("Diproduksi oleh PT Pangan Sejahtera", 10, 70, 320, 90),
            _line("Daftar Bahan: gandum utuh, madu,", 10, 110, 310, 130),
            _line("kacang almond, garam laut.", 10, 135, 290, 155),
        ]
    )
    roi = segment_roi(ocr)
    assert roi.found is True
    assert "daftar bahan" in roi.anchors_hit
    assert roi.stop_hit is None
    assert [ln.text for ln in roi.lines] == [
        "Daftar Bahan: gandum utuh, madu,",
        "kacang almond, garam laut.",
    ]


def test_layout_3_bilingual_id_and_en() -> None:
    ocr = _ocr(
        [
            _line("Komposisi: tepung terigu, gula", 10, 10, 300, 30),
            _line("Diproduksi oleh PT Lokal", 10, 40, 260, 60),
            _line("Ingredients: wheat flour, sugar,", 10, 80, 310, 100),
            _line("egg powder, soy lecithin.", 10, 105, 280, 125),
            _line("Storage: keep in cool dry place", 10, 140, 300, 160),
        ]
    )
    roi = segment_roi(ocr)
    assert roi.found is True
    assert "komposisi" in roi.anchors_hit
    assert "ingredients" in roi.anchors_hit
    assert [ln.text for ln in roi.lines] == [
        "Komposisi: tepung terigu, gula",
        "Ingredients: wheat flour, sugar,",
        "egg powder, soy lecithin.",
    ]


def test_layout_4_no_anchors_processes_all_text() -> None:
    ocr = _ocr(
        [
            _line("tepung terigu, gula, mentega,", 10, 10, 290, 30),
            _line("susu skim bubuk, garam", 10, 35, 260, 55),
        ]
    )
    roi = segment_roi(ocr)
    assert roi.found is False
    assert roi.anchors_hit == []
    assert [ln.text for ln in roi.lines] == [
        "tepung terigu, gula, mentega,",
        "susu skim bubuk, garam",
    ]


def test_layout_5_two_columns_clean_separation() -> None:
    # Left column: Ingredients; Right column: Nutrition Facts at overlapping y positions.
    ocr = _ocr(
        [
            _line("SNACK RENYAH", 150, 5, 360, 28),  # spanning header
            _line("Komposisi:", 10, 50, 120, 70),
            _line("Informasi Nilai Gizi", 300, 50, 480, 70),
            _line("tepung terigu, gula,", 10, 78, 200, 98),
            _line("Takaran Saji 30g", 300, 78, 460, 98),
            _line("susu bubuk, keju.", 10, 106, 190, 126),
            _line("Energi 140 kkal", 300, 106, 450, 126),
        ]
    )
    ordered = order_reading(ocr.lines)
    assert [ln.text for ln in ordered] == [
        "SNACK RENYAH",
        "Komposisi:",
        "tepung terigu, gula,",
        "susu bubuk, keju.",
        "Informasi Nilai Gizi",
        "Takaran Saji 30g",
        "Energi 140 kkal",
    ]
    roi = segment_roi(ocr)
    assert roi.found is True
    assert [ln.text for ln in roi.lines] == [
        "Komposisi:",
        "tepung terigu, gula,",
        "susu bubuk, keju.",
    ]


def test_layout_6_allergen_box_separated_after_stop_anchor() -> None:
    ocr = _ocr(
        [
            _line("Komposisi: tepung jagung, minyak nabati, garam.", 10, 10, 380, 30),
            _line("Diproduksi oleh PT Cemilan Jaya", 10, 45, 300, 65),
            _line("BPOM RI MD 1234567890", 10, 75, 250, 95),
            _line("Simpan di tempat sejuk dan kering", 10, 105, 310, 125),
            # Separate allergen box at bottom
            _line("Dapat mengandung kacang tanah dan telur.", 10, 160, 360, 180),
        ]
    )
    roi = segment_roi(ocr)
    assert roi.found is True
    assert [ln.text for ln in roi.lines] == [
        "Komposisi: tepung jagung, minyak nabati, garam.",
        "Dapat mengandung kacang tanah dan telur.",
    ]


def test_layout_7_standalone_allergen_header_pulls_next_line() -> None:
    ocr = _ocr(
        [
            _line("Netto 50g", 10, 10, 100, 30),
            _line("Informasi Alergen:", 10, 50, 180, 70),
            _line("Susu, Kedelai, Gandum", 10, 75, 220, 95),
            _line("Exp: 12/2027", 10, 110, 140, 130),
        ]
    )
    roi = segment_roi(ocr)
    assert roi.found is True
    assert [ln.text for ln in roi.lines] == [
        "Informasi Alergen:",
        "Susu, Kedelai, Gandum",
    ]


def test_layout_8_shuffled_boxes_reconstructed_left_to_right_top_to_bottom() -> None:
    lines = [
        _line("susu bubuk", 150, 42, 260, 62),
        _line("tepung terigu,", 130, 10, 260, 30),
        _line("gula,", 20, 40, 80, 60),
        _line("Komposisi:", 20, 12, 115, 32),
    ]
    ordered = order_reading(lines)
    assert [ln.text for ln in ordered] == ["Komposisi:", "tepung terigu,", "gula,", "susu bubuk"]
