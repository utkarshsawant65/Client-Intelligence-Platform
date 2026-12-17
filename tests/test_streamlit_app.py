"""Smoke tests for the Streamlit UI: every view renders without exceptions (headless, no browser, no API calls)."""
import pytest

from src import db
from src.config import ROOT

st_testing = pytest.importorskip("streamlit.testing.v1")
pytestmark = pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")


@pytest.fixture
def app(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)          # UI must work without a key
    monkeypatch.setattr("src.cli._load_dotenv", lambda path: None)  # ...and must not read the real .env
    monkeypatch.setattr("src.llm.ollama_models", lambda *a, **k: [])         # ...and no local model running
    import streamlit as st
    st.cache_data.clear()
    at = st_testing.AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=120)
    return at.run()


def test_account_view_renders(app):
    assert not app.exception
    assert any("Client Intelligence Workbench" in m.value for m in app.sidebar.markdown)


def test_no_client_preselected_and_list_shows_names_not_ids(app):
    box = app.selectbox(key="cid")
    assert box.value is None and box.placeholder == "Select or type a client…"
    assert not any(o.startswith("C0") for o in box.options)
    assert any("Select or type a client" in i.value for i in app.info)


def test_every_trigger_renders_for_a_client_without_saved_run(app):
    app.selectbox(key="cid").set_value("C018").run()
    for trigger in ("renewal", "meeting_prep", "upsell", "at_risk"):
        app.radio(key="trigger").set_value(trigger).run()
        assert not app.exception


def test_portfolio_view_and_open_account(app):
    app.radio(key="view").set_value("Portfolio Radar").run()
    assert not app.exception and any("Portfolio Radar" in m.value for m in app.markdown)
    app.selectbox(key="open_target").set_value("C007").run()
    assert not app.exception
    assert app.radio(key="view").value == "Account Intelligence" and app.selectbox(key="cid").value == "C007"


def open_saved_run(app):
    app.selectbox(key="cid").set_value("C001").run()
    app.radio(key="trigger").set_value("renewal").run()        # saved run with quality scores, audit and trace
    assert not app.exception


def test_saved_run_offers_pdf_and_every_output_file(app):
    open_saved_run(app)
    labels = [b.proto.label for b in app.get("download_button")]
    assert labels[0] == "Download PDF"
    assert {"briefing.md", "evidence.json", "trace.jsonl"} <= set(labels)


def test_main_view_has_three_tabs_and_no_status_chips_when_all_checks_pass(app):
    open_saved_run(app)
    assert [t.label for t in app.tabs] == ["Briefing", "How it was checked", "More detail"]
    assert not any("numbers grounded" in m.value for m in app.markdown)
    assert "C001" not in app.markdown[0].value.split("tip-body")[0]     # the ID is only in the hover


def test_every_more_detail_page_renders_and_metric_tooltips_start_with_title(app):
    open_saved_run(app)
    for page in app.radio(key="more_page").options:
        app.radio(key="more_page").set_value(page).run()
        assert not app.exception, page
        for m in app.metric:
            assert m.proto.help.startswith(f"**{m.label}**"), m.label


def test_developer_portal_opens_and_closes(app):
    open_saved_run(app)
    portal = next(b for b in app.sidebar.button if b.label == "Developer portal")
    portal.click().run()
    assert not app.exception
    assert any("Developer portal" in m.value for m in app.markdown) and not app.tabs
    next(b for b in app.sidebar.button if b.label == "Close developer portal").click().run()
    assert not app.exception and [t.label for t in app.tabs][0] == "Briefing"


def test_portal_switches_to_production_architecture_and_back(app):
    open_saved_run(app)
    next(b for b in app.sidebar.button if b.label == "Developer portal").click().run()
    next(b for b in app.button if b.label == "Production architecture").click().run()
    assert not app.exception
    assert any("production architecture (target)" in m.value for m in app.markdown)
    next(b for b in app.button if b.label == "Current system").click().run()
    assert not app.exception and any("how the backend builds a briefing" in m.value for m in app.markdown)


# Typing free text into the client box cannot be driven by AppTest (it fails on any selectbox value outside the
# option list); the wording is unit-tested in test_resolve_client.py and the flow was checked in a browser.
def test_sidebar_info_lives_in_tooltips(app):
    assert app.radio(key="trigger").help.count("**") >= 8            # every trigger, bold, with its question
    assert not any("Request configuration" in m.value for m in app.sidebar.markdown)


def test_generate_disabled_without_any_model(app):
    assert app.sidebar.button[0].disabled


def test_model_selector_lists_claude_and_local_models(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr("src.cli._load_dotenv", lambda path: None)
    monkeypatch.setattr("src.llm.ollama_models", lambda *a, **k: ["llama3.2", "deepseek-r1"])
    import streamlit as st
    st.cache_data.clear()
    at = st_testing.AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=120).run()
    options = at.sidebar.selectbox(key="model_choice").options
    assert options[0].startswith("Claude Opus 5.5 (local fallback") and "Local: deepseek-r1" in options
    assert at.sidebar.button[0].disabled                               # no client chosen yet
    at.selectbox(key="cid").set_value("C001").run()
    assert not at.sidebar.button[0].disabled
