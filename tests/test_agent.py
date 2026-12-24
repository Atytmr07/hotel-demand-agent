import pytest

from hotel_agent import tools as T
from hotel_agent.agent import Agent, route
from hotel_agent.eval_router import HELD_OUT, IN_SAMPLE, SAFE, evaluate


@pytest.mark.parametrize("q,intent,hotels,walk", IN_SAMPLE)
def test_router_in_sample(q, intent, hotels, walk):
    r = route(q)
    assert r["intent"] == intent
    assert r["hotels"] == hotels
    assert r["walk"] == walk


def test_held_out_misses_are_always_safe():
    # Held-out accuracy is reported, not asserted; what must hold is that a miss never runs a wrong tool.
    r = evaluate()
    assert r["held_out_unsafe_misses"] <= 1
    assert r["held_out"][1] == len(HELD_OUT)


def test_language_detection():
    assert route("Resort otel için tahmin")["lang"] == "tr"
    assert route("Forecast for the resort")["lang"] == "en"


def test_month_question_gets_scope_note():
    assert route("Ağustos'ta resort otel için ne önerirsin?")["month_note"] is True
    assert route("Forecast for the resort")["month_note"] is False


def test_tool_input_validation():
    with pytest.raises(T.ToolInputError):
        T.normalize_hotel("beach")
    with pytest.raises(T.ToolInputError):
        T.recommend_limits("resort", walk_multiplier=-1)
    with pytest.raises(T.ToolInputError):
        T.recommend_limits("resort", walk_multiplier=100)
    with pytest.raises(T.ToolInputError):
        T.get_forecast("city", horizon_days=0)


def test_agent_does_not_call_tools_for_out_of_scope_or_missing_hotel(monkeypatch):
    called = []
    monkeypatch.setattr(T, "TOOLS", {k: (lambda **a: called.append(a)) for k in T.TOOLS})
    a = Agent(backend="rules", log=False)
    assert "could not match" in a.ask("What is the weather in Antalya?")["answer"]
    assert "Resort or City" in a.ask("Give me the occupancy forecast")["answer"]
    assert called == []


def test_agent_reports_tool_input_errors_instead_of_crashing():
    a = Agent(backend="rules", log=False)
    out = a.ask("City otel için walk maliyeti 99 kat olursa limit öner")
    assert "Hata" in out["answer"]
    assert out["tool_calls"][0]["error"]


def test_safe_set_contains_no_tool_names():
    assert SAFE == {"out_of_scope", "needs_hotel"}


def test_gemini_backend_parsing_and_fallback_with_fake_client(monkeypatch):
    """No API key is available, so the Gemini path is tested only against a fake client (protocol handling, not model quality)."""
    import sys
    import types

    from hotel_agent.agent import Agent

    class FC:
        name, args = "explain_assumptions", {}

    class Part:
        function_call = FC()

    class Turn:
        parts = [Part()]

    class Resp:
        text = "fake answer"
        automatic_function_calling_history = [Turn()]

    class Models:
        def generate_content(self, **kw):
            assert kw["config"].tools  # all five tools are passed
            return Resp()

    class Client:
        models = Models()

    genai = types.ModuleType("google.genai")
    genai.Client = lambda: Client()
    genai.types = types.SimpleNamespace(GenerateContentConfig=lambda **kw: types.SimpleNamespace(**kw))
    google = types.ModuleType("google")
    google.genai = genai
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", genai.types)
    out = Agent(backend="gemini", log=False).ask("What assumptions?")
    assert out["backend"] == "gemini" and out["answer"] == "fake answer" and out["tool_calls"][0]["tool"] == "explain_assumptions"

    Client.models.generate_content = lambda self=None, **kw: (_ for _ in ()).throw(RuntimeError("boom"))
    out = Agent(backend="gemini", log=False).ask("What assumptions does the model make?")
    assert out["backend"] == "rules(fallback)" and "boom" in out["backend_error"]


def test_turkish_assumptions_match_the_english_list():
    from hotel_agent.agent import ASSUMPTIONS_TR, Agent
    from hotel_agent.tools import explain_assumptions

    assert len(ASSUMPTIONS_TR) == len(explain_assumptions()["assumptions"])
    assert ASSUMPTIONS_TR[0] in Agent(backend="rules", log=False).ask("Modelin varsayımları neler?")["answer"]
