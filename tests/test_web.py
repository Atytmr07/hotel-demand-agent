import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
WEB = ROOT / "web"


def node(code: str, data) -> object:
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    src = f"import * as M from {json.dumps((WEB / 'model.js').as_uri())}; let s=''; for await (const c of process.stdin) s+=c; const D=JSON.parse(s); console.log(JSON.stringify({code}))"
    r = subprocess.run(["node", "--input-type=module", "-e", src], input=json.dumps(data), capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_browser_model_matches_python():
    from hotel_agent.planner import CAREFUL, income, planner_limit

    rng, cases = np.random.default_rng(0), []
    for _ in range(12):
        rooms = int(rng.integers(5, 90))
        b = rng.integers(0, int(rooms * 2.2), 60)
        cases.append(dict(rooms=rooms, ratio=float(rng.choice([0, 0.5, 1.5, 4])), h=[["d", int(x), int(rng.binomial(x, 0.7))] for x in b]))
    s = json.loads((WEB / "data" / "samples.json").read_text())
    cases += [dict(rooms=v["rooms"], ratio=1.5, h=[["d", b, a] for b, a in zip(v["bookings"], v["arrivals"])]) for v in s.values()]
    got = node("D.map(c=>{const g=M.suggest(c.h,c.rooms,c.ratio);return [g.best,g.careful,M.outcome(g.best,c.h,c.rooms,c.ratio).income]})", cases)
    for c, (best, careful, inc) in zip(cases, got):
        b, a = [x[1] for x in c["h"]], [x[2] for x in c["h"]]
        assert best == planner_limit(b, a, c["rooms"], c["ratio"])
        assert careful == planner_limit(b, a, c["rooms"], c["ratio"], CAREFUL)
        assert inc == pytest.approx(income([best], b, a, c["rooms"], c["ratio"])[0])


def test_limit_agrees_with_the_paired_model_of_the_paper():
    """Same highest income as the enumeration used for the paper, whenever that one is not cut off at twice the capacity."""
    from hotel_agent.optimize import Params, Scenarios, fast_limit
    from hotel_agent.planner import income, planner_limit

    rng = np.random.default_rng(1)
    b = rng.integers(20, 75, 300).astype(float)
    a = np.round(b * rng.uniform(0.5, 1, 300))
    paper = fast_limit(1.0, Params(40, 1.0, 2.0), Scenarios(b - 1, a / b))
    x, y = income([paper, planner_limit(b, a, 40, 2.0)], b, a, 40, 2.0)
    assert x == pytest.approx(y)


def test_reading_pasted_nights():
    text = "Tarih;Rezervasyon;Gelen\n01.05.2026;120;96\n2.5.2026;100;101\n31.02.2026;5;4\n03.05.2026;x;4\n04.05.26;80;80\n"
    r = node("M.parseNights(D)", text)
    assert r["rows"] == [["2026-05-01", 120, 96], ["2026-05-04", 80, 80]]
    assert r["bad"] == [[3, "more"], [4, "date"], [5, "number"]]
    assert node("M.parseNights(D)", "05/13/2026,10,9\n05/02/2026,10,8")["rows"][0] == ["2026-05-02", 10, 8]
    assert node("M.parseNights(D)", "")["rows"] == []


def test_both_languages_have_every_text():
    k = node("(await import(D)).TEXT", (WEB / "text.js").as_uri())
    assert set(k["en"]) == set(k["tr"])
    import re

    slots = lambda x: sorted(set(re.findall(r"\{\w\}", str(x))))
    assert all(slots(k["en"][n]) == slots(k["tr"][n]) for n in k["en"])


def test_server_delivers_the_page_and_answers_questions():
    from fastapi.testclient import TestClient

    from app import app

    c = TestClient(app)
    r = c.get("/")
    assert r.status_code == 200 and "Fullhouse" in r.text and "default-src 'self'" in r.headers["content-security-policy"]
    assert c.get("/api/health").json() == {"ok": True}
    a = c.post("/api/ask", json={"question": "What assumptions does the model make?"}).json()
    assert "capacity" in a["answer"] and a["tool_calls"][0]["tool"] == "explain_assumptions"
    assert c.post("/api/ask", json={"question": ""}).status_code == 422
    assert c.post("/api/ask", json={"question": "x" * 301}).status_code == 422
    assert c.get("/../app.py").status_code == 404


def test_what_the_app_says_about_its_test_is_true():
    e = json.loads((WEB / "data" / "evidence.json").read_text())
    assert len(e) == 12
    ratio = [(1 + v["vs_none"]["careful"][0] / 100) / (1 + v["vs_none"]["best"][0] / 100) - 1 for v in e.values()]
    assert -0.045 < min(ratio) and max(ratio) < -0.005  # "1 to 4% less"
    assert all(v["walked_per_100_nights"]["careful"] < v["walked_per_100_nights"]["best"] for v in e.values())
    assert all(v["vs_rule"]["best"][0] < 0.5 for k, v in e.items() if k.startswith("city|0.5"))
    assert all(v["vs_rule"]["best"][0] > 1 for k, v in e.items() if not k.startswith("city|0.5"))
