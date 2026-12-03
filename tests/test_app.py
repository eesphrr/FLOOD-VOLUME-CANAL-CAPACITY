"""Headless Streamlit run (streamlit.testing) of the complete app with the sample cases."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
CASE1 = "Case 1 - Realistic trapezoidal canal"
CASE2 = "Case 2 - Simple rectangular canal (hand-checkable)"
CASE3 = "Case 3 - Invalid rating curve (equal water levels)"


def run_case(label):
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    at.selectbox[0].set_value(label).run()
    at.button[0].click().run()
    return at


def test_case2_end_to_end_all_pages():
    at = run_case(CASE2)
    assert not at.exception and "result" in at.session_state
    for page in ("2 · Results", "3 · Step-by-Step", "About & Assumptions"):
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, page
        assert any("Disclaimer" in c.value for c in at.caption), page      # disclaimer on every screen
    at.sidebar.radio[0].set_value("2 · Results").run()
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["R²"] == "1.0000"
    assert metrics["Maximum flow rate"] == "8.000 m³/s"
    assert metrics["Total flood volume (Trapezoidal)"] == "9,600.0 m³"
    assert metrics["Estimated overflow volume"] == "433.7 m³"

def test_case1_runs():
    at = run_case(CASE1)
    assert not at.exception and "result" in at.session_state

def test_case3_shows_error_and_no_result():
    at = run_case(CASE3)
    assert not at.exception and "result" not in at.session_state
    assert any("all water level values are equal" in e.value for e in at.error)

def test_results_page_without_run_is_friendly():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.sidebar.radio[0].set_value("2 · Results").run()
    assert not at.exception and any("No results yet" in i.value for i in at.info)

def test_invalid_manual_parameter_blocks_run():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.selectbox[0].set_value(CASE2).run()
    at.number_input[5].set_value(1.2).run()                                  # freeboard = canal depth
    at.button[0].click().run()
    assert not at.exception and "result" not in at.session_state
    assert any("Freeboard must be smaller" in e.value for e in at.error)
