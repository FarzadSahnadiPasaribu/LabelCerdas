"""Default opening landing page route (`/`) — static only, never invokes OCR."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from app.ui.landing import render_landing_page  # noqa: E402

render_landing_page()
