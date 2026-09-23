"""Smoke test: the Streamlit app loads sample data and every tab renders without errors."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "prototype_ui" / "streamlit_app.py")


def test_app_renders_all_tabs():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    at.sidebar.button[0].click().run()  # "Use sample data"
    assert not at.exception
    labels = [m.label for m in at.metric]
    for label in ("Cash balance", "Runway", "Payments flagged for review", "Recall"):
        assert label in labels
    at.radio[0].set_value("Hiring").run()
    assert not at.exception
    assert sum("no AI language model" in m.value for m in at.markdown) == 3  # footer on every tab
