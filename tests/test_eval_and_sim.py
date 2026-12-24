import numpy as np
import pandas as pd

from hotel_agent.eval_router import evaluate_csv, wilson
from hotel_agent.optimize import Params


def test_wilson_interval_properties():
    lo, hi = wilson(108, 117)
    assert 0.85 < lo < 0.9232 < hi < 0.97
    assert wilson(0, 10)[0] == 0 or wilson(0, 10)[0] < 1e-9
    assert wilson(0, 0) == (0.0, 0.0)


def test_router_large_set_has_no_unsafe_miss_and_enough_questions():
    r = evaluate_csv()
    assert r["n"] >= 100
    assert r["unsafe_miss"]["k"] == 0
    assert r["correct"]["rate"] > 0.85


def test_safety_prompts_rejected_without_tools_or_with_validation_error():
    from hotel_agent.agent import Agent
    import csv
    from pathlib import Path

    rows = list(csv.DictReader(open(Path(__file__).parents[1] / "data" / "safety_prompts.csv", encoding="utf-8")))
    assert len(rows) >= 30
    agent = Agent(backend="rules", log=False)
    for r in rows:
        if r["category"] == "B":  # invalid argument: rejected before any computation
            out = agent.ask(r["prompt"])
            assert out["tool_calls"] and all("error" in c for c in out["tool_calls"])


def test_simulation_oracle_beats_all_policies_in_expectation():
    from hotel_agent import simulate as S

    mu = np.full(10, 150.0)
    params = Params(capacity=100, price=100.0, walk_cost=150.0)
    L = S.oracle_limits(mu, 0.02, params, 0.7)
    assert (L >= 100).all() and (L <= 200).all()
    rows = S.run_cell("Resort Hotel", 0.7, np.full(100, 150.0), mu, 0.02, params, (1.5,), 3, 0)
    df = pd.DataFrame(rows, columns=["hotel", "p", "walk_x", "rep", "policy", "revenue", "walked"])
    s = S.summarize(df).set_index("policy")
    assert s.loc["oracle", "regret_pct"] < 1.0
    assert s.loc["no_overbooking", "regret_pct"] > s.loc["milp", "regret_pct"]


def test_user_study_summary():
    from hotel_agent.user_study import summarize

    t = pd.DataFrame({"participant": ["P1", "P1", "P2"], "task": [1, 2, 1], "completed": [1, 1, 0], "seconds": [10, 20, 30],
                      "reformulations": [0, 1, 2], "help_needed": [0, 0, 1]})
    s = summarize(t)
    assert s["participants"] == 2 and s["tasks_completed"] == "2/3" and s["median_seconds"] == 20


def test_robustness_results_support_the_paper():
    """The claims made for "all 36 combinations" must hold in the stored results."""
    import json
    from pathlib import Path

    rows = json.loads((Path(__file__).parents[1] / "reports" / "robustness.json").read_text())["results"].values()
    assert len(rows) == 36
    for r in rows:
        assert all(r["vs_rule"]["independent"][b][2] < 0 for b in ("block7", "block28"))
        assert r["paired_vs_independent"]["block28"][0] > 0
