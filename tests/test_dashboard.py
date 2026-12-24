"""Streamlit execution tests exercise every page with genuine calculated artifacts."""
from streamlit.testing.v1 import AppTest
from src.settings import ROOT
import pytest

def test_dashboard_pages():
    if not list((ROOT/'reports/runs').glob('*quick*/summary.json')):
        pytest.skip('Generate quick experiment before dashboard integration test')
    app = AppTest.from_file(str(ROOT/'dashboard/app.py'), default_timeout=90).run()
    assert not app.exception
    # Select the small fixture run to exercise UI code without full-data plot overhead.
    experiment = app.sidebar.selectbox[0]
    fixture_path = next(p for p in experiment.options if 'metro-quick-' in p)
    experiment.select(next(p for p in sorted((ROOT/'reports/runs').glob('*/summary.json'), key=lambda p:p.stat().st_mtime, reverse=True) if p.parent.name == fixture_path)).run()
    for page in app.sidebar.radio[0].options:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, page
