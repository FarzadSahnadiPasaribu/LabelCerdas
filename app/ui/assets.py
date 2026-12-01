"""Runtime asset inliner for Streamlit Community Cloud compatibility."""

from __future__ import annotations

import base64
import functools
import mimetypes
import re
from pathlib import Path

_APP_STATIC_DIR = Path(__file__).resolve().parents[1] / "static"

_MIME_OVERRIDES: dict[str, str] = {
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".js": "application/javascript",
    ".json": "application/json",
}

_ASSET_URL_RE = re.compile(r"""(["'\(])(/app/static/[^"'\)\s]+)(["'\)])""")
_SCRIPT_TAG_RE = re.compile(
    r"""<script\s+src=["'](/app/static/[^"']+\.js)["']\s*></script>""",
    re.IGNORECASE,
)


@functools.lru_cache(maxsize=64)
def _file_data_uri(rel_path: str) -> str | None:
    target = (_APP_STATIC_DIR / rel_path).resolve()
    if not target.is_file() or _APP_STATIC_DIR.resolve() not in target.parents:
        return None
    suffix = target.suffix.lower()
    mime = (
        _MIME_OVERRIDES.get(suffix)
        or mimetypes.guess_type(target.name)[0]
        or "application/octet-stream"
    )
    b64 = base64.b64encode(target.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _replace_asset_urls(text: str) -> str:
    def _sub(match: re.Match[str]) -> str:
        lead, url, trail = match.group(1), match.group(2), match.group(3)
        rel = url.removeprefix("/app/static/")
        uri = _file_data_uri(rel)
        return f"{lead}{uri}{trail}" if uri is not None else match.group(0)

    return _ASSET_URL_RE.sub(_sub, text)


@functools.lru_cache(maxsize=8)
def _inlined_script_block(rel_path: str) -> str | None:
    target = (_APP_STATIC_DIR / rel_path).resolve()
    if not target.is_file() or _APP_STATIC_DIR.resolve() not in target.parents:
        return None
    js_code = _replace_asset_urls(target.read_text(encoding="utf-8"))

    prefix = ""
    if rel_path == "landing/landing.js":
        demo_path = _APP_STATIC_DIR / "landing" / "demo.json"
        lex_path = _APP_STATIC_DIR / "landing" / "lexicon.json"
        if demo_path.is_file() and lex_path.is_file():
            demo_raw = demo_path.read_text(encoding="utf-8").replace("</", "<\\/")
            lex_raw = lex_path.read_text(encoding="utf-8").replace("</", "<\\/")
            prefix = (
                "(function(){"
                f"const m={{'/app/static/landing/demo.json':{demo_raw},"
                f"'/app/static/landing/lexicon.json':{lex_raw}}};"
                "const g=typeof window!=='undefined'?window:globalThis;"
                "const f=g.fetch?g.fetch.bind(g):null;"
                "g.fetch=function(u,o){"
                "if(typeof u==='string'&&Object.prototype.hasOwnProperty.call(m,u)){"
                "return Promise.resolve({ok:true,status:200,"
                "json:()=>Promise.resolve(m[u]),"
                "text:()=>Promise.resolve(JSON.stringify(m[u]))});}"
                "return f?f(u,o):Promise.reject(new Error('fetch unavailable'));"
                "};})();\n"
            )

    safe_js = (prefix + js_code).replace("</", "<\\/")
    return f"<script>{safe_js}</script>"


def inline_static_assets(markup: str) -> str:
    """Convert `/app/static/*` scripts, JSON fetches, fonts, and SVGs into Data URIs."""
    def _sub_script(match: re.Match[str]) -> str:
        rel = match.group(1).removeprefix("/app/static/")
        block = _inlined_script_block(rel)
        return block if block is not None else match.group(0)

    return _replace_asset_urls(_SCRIPT_TAG_RE.sub(_sub_script, markup))
