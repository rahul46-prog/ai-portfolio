"""Drives the real Streamlit app with a fake Groq client (no network)."""
import json, os, sys
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT); sys.path.insert(0, ROOT)

PLANS = {
    "total": {"answerable": True, "filters": [], "group_by": [], "metric": "revenue", "agg": "sum"},
    "profit": {"answerable": False},
}

class FakeClient:
    class chat:
        class completions:
            @staticmethod
            def create(model, messages, **kw):
                sysmsg, user = messages[0]["content"], messages[1]["content"]
                if "query plan" in sysmsg.lower():
                    out = PLANS["profit"] if "profit" in user else PLANS["total"]
                else:
                    out = {"explanation": "Total is shown.", "follow_ups": ["Q1?", "Q2?"]}
                m = type("M", (), {"content": json.dumps(out)})
                return type("R", (), {"choices": [type("C", (), {"message": m})]})

def run(q):
    with patch("groq.Groq", lambda api_key: FakeClient), patch.dict(os.environ, {"GROQ_API_KEY": "x"}):
        at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=30).run()
        assert not at.exception, at.exception
        at.chat_input[0].set_value(q).run()
        assert not at.exception, at.exception
        return at

def test_loads_without_upload():
    with patch.dict(os.environ, {"GROQ_API_KEY": "x"}):
        at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=30).run()
    assert not at.exception and not at.error
    assert any("Orders" == m.label for m in at.metric)

def test_answer_flow():
    at = run("What is the total revenue?")
    assert len(at.chat_message) >= 2
    assert any("Total is shown" in m.value for m in at.markdown)
    assert len(at.dataframe) >= 2   # preview + result

def test_unanswerable_flow():
    at = run("What is the total profit?")
    assert any("does not contain that information" in m.value for m in at.markdown)

def test_missing_key_is_graceful():
    with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False), patch("app.load_dotenv", create=True):
        at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=30).run()
    assert not at.exception
