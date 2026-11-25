"""LabelCerdas multi-page router (`/` landing beranda -> `/pindai` scanner app)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="LabelCerdas",
    layout="wide",
    initial_sidebar_state="collapsed",
)

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

_PAGES_DIR = Path(__file__).resolve().parent / "pages"

_navigation = st.navigation(
    [
        st.Page(_PAGES_DIR / "beranda.py", title="LabelCerdas", default=True),
        st.Page(_PAGES_DIR / "pindai.py", title="Pindai Label — LabelCerdas", url_path="pindai"),
    ],
    position="hidden",
)
_navigation.run()
