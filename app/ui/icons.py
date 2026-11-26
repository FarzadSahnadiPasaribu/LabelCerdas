"""Bespoke 24x24 geometric allergen pictograms (Step I2 L6 & Step I3 A5).

Design system:
- 24x24 viewBox, 2px stroke, square caps, miter joins, `currentColor`, zero external icon libraries.
- Served as static `.svg` files under `/app/static/icons/allergen/<key>.svg` for CSS `mask-image`
  rendering inside `st.html` (works with or without JS), and available as raw inline `<svg>` strings
  for the interactive viewer component (`A5`).
"""

from __future__ import annotations

from pathlib import Path

_SVG_OPEN = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="square" '
    'stroke-linejoin="miter" aria-hidden="true">'
)
_SVG_CLOSE = "</svg>"

ALLERGEN_ICON_BODIES: dict[str, str] = {
    "gluten": (
        '<path d="M12 21V4"/>'
        '<path d="M12 17L7 13M12 17L17 13"/>'
        '<path d="M12 12.5L7 8.5M12 12.5L17 8.5"/>'
        '<path d="M12 8L8.5 4.5M12 8L15.5 4.5"/>'
    ),
    "telur": (
        '<path d="M12 3C8 3 5.5 8.5 5.5 13.5C5.5 17.8 8.3 21 12 21'
        'C15.7 21 18.5 17.8 18.5 13.5C18.5 8.5 16 3 12 3Z"/>'
        '<circle cx="12" cy="14" r="2.5"/>'
    ),
    "ikan": (
        '<path d="M3 12C6 7.5 11.5 6.5 16 9.5L21 6.5V17.5L16 14.5C11.5 17.5 6 16.5 3 12Z"/>'
        '<rect x="7.5" y="11" width="2" height="2" fill="currentColor" stroke="none"/>'
    ),
    "krustasea": (
        '<path d="M16 5.5C10.8 4.8 6.5 8.2 6.5 13.2C6.5 17.2 9.5 19.5 13.5 19.5L16.5 17"/>'
        '<path d="M16 5.5L20 3.5M16 5.5L19.5 8.5"/>'
        '<path d="M9.5 9.5L12 11.5M8.5 13.5L11.5 14"/>'
    ),
    "kacang_tanah": (
        '<path d="M12 3C9.2 3 7.5 4.8 7.5 7.3C7.5 9.2 9 10.6 9 12'
        "C9 13.4 7.5 14.8 7.5 16.7C7.5 19.2 9.2 21 12 21"
        "C14.8 21 16.5 19.2 16.5 16.7C16.5 14.8 15 13.4 15 12"
        'C15 10.6 16.5 9.2 16.5 7.3C16.5 4.8 14.8 3 12 3Z"/>'
        '<path d="M10 7.5H14M10 16.5H14"/>'
    ),
    "kedelai": (
        '<path d="M4.5 18.5C4.5 10.5 10.5 4.5 18.5 4.5C19.5 12.5 13.5 18.5 4.5 18.5Z"/>'
        '<circle cx="9.2" cy="14.5" r="1.4" fill="currentColor" stroke="none"/>'
        '<circle cx="12.2" cy="11.8" r="1.4" fill="currentColor" stroke="none"/>'
        '<circle cx="15" cy="9" r="1.4" fill="currentColor" stroke="none"/>'
    ),
    "susu": (
        '<path d="M12 3L6.5 11.2C5.8 12.3 5.5 13.5 5.5 14.8C5.5 18.3 8.4 21 12 21'
        'C15.6 21 18.5 18.3 18.5 14.8C18.5 13.5 18.2 12.3 17.5 11.2L12 3Z"/>'
        '<path d="M9.2 14.5C9.2 16.2 10.4 17.5 12 17.5"/>'
    ),
    "kacang_pohon": (
        '<path d="M12 3C7.5 7 6 11.2 6 14.8C6 18.4 8.7 21 12 21'
        'C15.3 21 18 18.4 18 14.8C18 11.2 16.5 7 12 3Z"/>'
        '<path d="M12 7.5V18M9.5 12V17M14.5 12V17"/>'
    ),
    "sulfit": (
        '<circle cx="12" cy="7.5" r="3"/>'
        '<circle cx="5.5" cy="17.5" r="2.5"/>'
        '<circle cx="18.5" cy="17.5" r="2.5"/>'
        '<path d="M10.2 10.2L7 15.2M13.8 10.2L17 15.2"/>'
    ),
    "moluska": (
        '<path d="M4 15L7 6H17L20 15L15.5 19H8.5L4 15Z"/>'
        '<path d="M12 6V19M8.5 6L10 19M15.5 6L14 19"/>'
    ),
}


def inline_allergen_svg(key: str) -> str:
    """Return an inline `<svg aria-hidden="true">` string using `currentColor`."""
    body = ALLERGEN_ICON_BODIES.get(key, ALLERGEN_ICON_BODIES["gluten"])
    return f"{_SVG_OPEN}{body}{_SVG_CLOSE}"


def write_allergen_svg_files(repo_root: Path) -> list[Path]:
    """Write static `.svg` files into `app/static/icons/allergen/` and `static/icons/allergen/`."""
    written: list[Path] = []
    for base in (
        repo_root / "app" / "static" / "icons" / "allergen",
        repo_root / "static" / "icons" / "allergen",
    ):
        base.mkdir(parents=True, exist_ok=True)
        for key in ALLERGEN_ICON_BODIES:
            path = base / f"{key}.svg"
            # Static mask SVGs use opaque black strokes/fills so alpha mask works cleanly
            content = inline_allergen_svg(key).replace("currentColor", "#000000") + "\n"
            path.write_text(content, encoding="utf-8")
            if "app" in base.parts:
                written.append(path)
    return written
