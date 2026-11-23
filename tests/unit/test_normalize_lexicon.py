from __future__ import annotations

from pathlib import Path

import pytest

from labelcerdas.lexicon import Lexicon, check_lexicon
from labelcerdas.normalize import Normalizer
from labelcerdas.text import norm_term


@pytest.fixture(scope="module")
def norm(lex: Lexicon) -> Normalizer:
    return Normalizer(lex)


def phrases(norm: Normalizer, text: str) -> list[str]:
    return [p.text for p in norm.normalize(text).phrases]


def test_nfkc_and_lowercase(norm: Normalizer) -> None:
    assert phrases(norm, "ＴＥＰＵＮＧ Terigu") == ["tepung terigu"]


def test_split_on_punctuation_and_conjunctions(norm: Normalizer) -> None:
    assert phrases(norm, "gula, garam; air (susu) dan telur & ikan") == [
        "gula",
        "garam",
        "air",
        "susu",
        "telur",
        "ikan",
    ]


def test_conjunction_marks_joined_prev(norm: Normalizer) -> None:
    ph = norm.normalize("kacang tanah dan gandum, susu").phrases
    assert [p.joined_prev for p in ph] == [False, True, False]


def test_sentence_ids_increase_after_period(norm: Normalizer) -> None:
    ph = norm.normalize("gula. susu").phrases
    assert [p.sentence_id for p in ph] == [0, 1]


def test_digit_confusion_fixed_only_when_hits_lexicon(norm: Normalizer) -> None:
    assert phrases(norm, "t3pung") == ["tepung"]
    assert phrases(norm, "s0su") == ["s0su"]  # 'sosu' is not a lexicon word: untouched
    assert phrases(norm, "te1ur") == ["telur"]


def test_numeric_patterns_protected(norm: Normalizer) -> None:
    assert phrases(norm, "10 mg/kg, 5% , 1.5 g") == ["10 mg", "kg", "5", "1.5 g"]
    assert phrases(norm, "e223, so2") == ["e223", "so2"]


def test_ins_codes(norm: Normalizer) -> None:
    assert phrases(norm, "ins223") == ["ins 223"]
    assert phrases(norm, "INS 223") == ["ins 223"]


def test_merge_split_word_only_with_lexicon(norm: Normalizer) -> None:
    assert phrases(norm, "gand um") == ["gandum"]
    assert phrases(norm, "ab cd") == ["ab cd"]
    assert phrases(norm, "tepung terigu") == ["tepung terigu"]


def test_hyphen_line_wrap_join(norm: Normalizer) -> None:
    nt = norm.normalize("tepung ter-\nigu")
    assert [p.text for p in nt.phrases] == ["tepung terigu"]
    assert nt.phrases[0].line_indices == [0, 1]
    assert nt.phrases[0].token_lines[1] == [0, 1]


def test_dash_between_words_is_not_wrap_join(norm: Normalizer) -> None:
    assert phrases(norm, "non-dairy creamer") == ["non dairy creamer"]


def test_line_mapping(norm: Normalizer) -> None:
    nt = norm.normalize_lines(["gula", "susu bubuk"])
    assert [p.line_indices for p in nt.phrases] == [[0, 1]]  # no separator between lines


def test_empty_and_symbol_only(norm: Normalizer) -> None:
    assert norm.normalize("").phrases == []
    assert norm.normalize("  ,, ;; ").phrases == []


def test_norm_term() -> None:
    assert norm_term("Non-Dairy  Creamer") == "non dairy creamer"
    assert norm_term("-free") == "free"


# ---- lexicon ----
def test_seed_lexicon_passes_check() -> None:
    report = check_lexicon()
    assert report.ok, report.errors
    assert len(report.coverage) == 9


def test_lexicon_loads_nine_categories(lex: Lexicon) -> None:
    assert len(lex.order) == 9
    assert lex.free_suffix is True
    assert ("tidak", "mengandung") in [c for c, _ in lex.cues]


def test_check_detects_problems(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        """
version: x
categories:
  a: {display: A, terms: [Susu, "", dup], ambiguous: []}
  b: {display: B, terms: [dup, other], ambiguous: [other]}
exclusions: [dup]
""",
        encoding="utf-8",
    )
    report = check_lexicon(bad)
    text = "\n".join(report.errors)
    assert "not lowercase" in text
    assert "empty term" in text
    assert "multiple categories" in text
    assert "both terms and ambiguous" in text
    assert "collides" in text


def test_check_reports_schema_error(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("version: x\nunknown: 1\ncategories: {}\n", encoding="utf-8")
    assert not check_lexicon(bad).ok
    assert not check_lexicon(tmp_path / "missing.yaml").ok
