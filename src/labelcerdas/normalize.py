"""Text normalization (PRD 7.5): NFKC, wrap joins, OCR digit fixes, phrase splitting."""

from __future__ import annotations

import itertools
import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from labelcerdas.lexicon import Lexicon
from labelcerdas.models import NormalizedText, Phrase
from labelcerdas.text import CONJUNCTIONS, clean, is_word, tokenize

# digit -> candidate letters (PRD 7.5 step 3, plus 3 -> e needed by test case 14)
_DIGIT_OPTS: dict[str, str] = {"0": "o", "1": "li", "3": "e", "5": "s", "8": "b"}
_PROTECT = re.compile(r"^(e\d{3}[a-z]?|ins\d{3}[a-z]?)$")
_INS_GLUED = re.compile(r"^(ins)(\d{3}[a-z]?)$")
_MAX_DIGITS_FIXED = 4


@dataclass
class _Tok:
    text: str
    lines: list[int] = field(default_factory=list)


class Normalizer:
    def __init__(self, lexicon: Lexicon) -> None:
        self.vocab = lexicon.vocab

    # --- public API -----------------------------------------------------
    def normalize(self, text: str) -> NormalizedText:
        return self.normalize_lines(text.split("\n"))

    def normalize_lines(self, lines: Sequence[str]) -> NormalizedText:
        toks = self._tokens(lines)
        phrases: list[Phrase] = []
        cur: list[_Tok] = []
        sentence = 0
        joined = False

        def flush(next_joined: bool) -> None:
            nonlocal cur, joined
            if cur:
                phrases.append(self._build_phrase(cur, sentence, joined))
                cur = []
            joined = next_joined

        for t in toks:
            if t.text in CONJUNCTIONS:
                flush(True)
            elif not is_word(t.text):
                flush(False)
                if t.text == ".":
                    sentence += 1
            else:
                cur.append(t)
        flush(False)
        return NormalizedText(phrases=phrases)

    # --- internals ------------------------------------------------------
    def _tokens(self, lines: Sequence[str]) -> list[_Tok]:
        toks: list[_Tok] = []
        pending_join = False
        for idx, line in enumerate(lines):
            cleaned = clean(line)
            raw = tokenize(cleaned)
            stripped = cleaned.rstrip()
            wrap = len(stripped) >= 2 and stripped.endswith("-") and stripped[-2].isalpha()
            for k, t in enumerate(raw):
                if k == 0 and pending_join and toks and is_word(t) and is_word(toks[-1].text):
                    toks[-1].text += t
                    toks[-1].lines.append(idx)
                else:
                    toks.append(_Tok(t, [idx]))
            if raw:
                pending_join = wrap and is_word(raw[-1])
        return toks

    def _build_phrase(self, toks: list[_Tok], sentence: int, joined: bool) -> Phrase:
        items = [_Tok(self._correct(t.text), list(t.lines)) for t in toks]
        items = self._split_ins(items)
        items = self._merge_split_words(items)
        tokens = [t.text for t in items]
        token_lines = [sorted(set(t.lines)) for t in items]
        line_indices = sorted({i for ls in token_lines for i in ls})
        return Phrase(
            text=" ".join(tokens),
            tokens=tokens,
            token_lines=token_lines,
            line_indices=line_indices,
            sentence_id=sentence,
            joined_prev=joined,
        )

    def _correct(self, tok: str) -> str:
        """Fix digit-for-letter confusions in words, only if the fix hits the lexicon."""
        if tok in self.vocab or _PROTECT.match(tok):
            return tok
        if (
            tok[0].isdigit()
            or not any(c.isdigit() for c in tok)
            or not any(c.isalpha() for c in tok)
        ):
            return tok
        digits = [c for c in tok if c.isdigit()]
        if len(digits) > _MAX_DIGITS_FIXED or any(d not in _DIGIT_OPTS for d in digits):
            return tok
        options = [_DIGIT_OPTS[c] if c.isdigit() else c for c in tok]
        for combo in itertools.product(*options):
            cand = "".join(combo)
            if cand in self.vocab:
                return cand
        return tok

    @staticmethod
    def _split_ins(items: list[_Tok]) -> list[_Tok]:
        out: list[_Tok] = []
        for t in items:
            m = _INS_GLUED.match(t.text)
            if m:
                out.append(_Tok(m.group(1), list(t.lines)))
                out.append(_Tok(m.group(2), list(t.lines)))
            else:
                out.append(t)
        return out

    def _merge_split_words(self, items: list[_Tok]) -> list[_Tok]:
        """Join OCR-split words ("gand um" -> "gandum") only if the result is a lexicon word."""
        out: list[_Tok] = []
        i = 0
        while i < len(items):
            a = items[i]
            if i + 1 < len(items):
                b = items[i + 1]
                merged = a.text + b.text
                if (
                    a.text.isalpha()
                    and b.text.isalpha()
                    and len(merged) >= 4
                    and merged in self.vocab
                    and not (a.text in self.vocab and b.text in self.vocab)
                ):
                    out.append(_Tok(merged, a.lines + b.lines))
                    i += 2
                    continue
            out.append(a)
            i += 1
        return out
