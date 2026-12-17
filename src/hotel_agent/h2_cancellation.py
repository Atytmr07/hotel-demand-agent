"""A6: does cancellation (show-rate) information matter more than demand information? Run: python -m hotel_agent.h2_cancellation
Pre-registration: reports/prereg_h2_cancellation.md. Output: reports/h2_cancellation.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from hotel_agent.backtest import default_params, prepare
from hotel_agent.forecast import forecast, mape, select_model, validation_errors
from hotel_agent.optimize import Scenarios, fast_limit, realized_revenue

REP = Path(__file__).resolve().parents[2] / "reports"
HOTELS = ("Resort Hotel", "City Hotel")
DEMAND = ("model_forecast", "oracle")
SHOW = ("pooled_history", "forecast", "oracle")


def run_hotel(hotel, walk=1.5, seed=0):
    p = prepare(hotel)
    params = default_params(p["bookings"], hotel, p["net"], walk)
    q = p["show_rate"].astype(float)
    first_cut = p["folds"][0]["cut"]
    q_model = select_model(q.iloc[:first_cut], 28, n_folds=2).best
    parts = {(d, s): [] for d in DEMAND for s in SHOW}
    mape_model, mape_pooled = [], []
    rules = {"rule_pooled": [], "rule_forecast": [], "rule_oracle": []}
    rng = np.random.default_rng(seed)
    for k, f in enumerate(p["folds"]):
        cut, idx = f["cut"], f["test_idx"]
        qa, ga = q.loc[idx].to_numpy(), p["gross"].loc[idx].astype(float).to_numpy()
        train_q = q.iloc[:cut]
        qhat = forecast(train_q, q_model, 28).clip(0.05, 1.0).to_numpy()
        qerr = validation_errors(train_q, q_model, 28, n_folds=3)
        pooled = train_q.to_numpy()
        mape_model.append(mape(qa, qhat))
        mape_pooled.append(mape(qa, np.full(len(qa), pooled.mean())))
        e_hist = np.asarray(f["errs"], float)
        e_s = np.clip(rng.choice(e_hist, 40), -0.9, 2.0)
        q_pool = np.clip(rng.choice(pooled, 40), 0.05, 1.0)
        q_noise = rng.choice(qerr, 40)
        zero = np.zeros(40)
        for name, qq in (("rule_pooled", pooled.mean()), ("rule_forecast", qhat.mean()), ("rule_oracle", qa.mean())):
            lims = pd.Series(int(round(params.capacity / max(float(qq), 0.05))), index=idx)
            rules[name].append(realized_revenue(lims, p["gross"], p["show_rate"], params))
        for d in DEMAND:
            for s in SHOW:
                lim = []
                for t in range(len(idx)):
                    g = f["pred"].iloc[t] if d == "model_forecast" else ga[t]
                    e = e_s if d == "model_forecast" else zero
                    qs = {"pooled_history": q_pool, "forecast": np.clip(qhat[t] * (1 + q_noise), 0.05, 1.0),
                          "oracle": np.full(40, float(np.clip(qa[t], 0.05, 1.0)))}[s]
                    lim.append(fast_limit(g, params, Scenarios(e, qs)))
                lims = pd.Series(lim, index=idx)
                parts[(d, s)].append(realized_revenue(lims, p["gross"], p["show_rate"], params))
    res = {k: pd.concat(v) for k, v in parts.items()}
    base = res[("model_forecast", "pooled_history")]["revenue"].sum()
    table = {f"{d}|{s}": {"revenue": float(r["revenue"].sum()), "vs_baseline_%": 100 * (r["revenue"].sum() / base - 1),
                          "walked": float(r["walked"].sum())} for (d, s), r in res.items()}
    rule_tab = {k: {"revenue": float(pd.concat(v)["revenue"].sum()), "vs_baseline_%": 100 * (pd.concat(v)["revenue"].sum() / base - 1),
                    "walked": float(pd.concat(v)["walked"].sum())} for k, v in rules.items()}
    return {"hotel": hotel, "walk": walk, "rules": rule_tab, "show_rate_model": q_model, "show_rate_mape_model_%": float(np.mean(mape_model)),
            "show_rate_mape_pooled_mean_%": float(np.mean(mape_pooled)), "table": table}


if __name__ == "__main__":
    out = [run_hotel(h) for h in HOTELS]
    (REP / "h2_cancellation.json").write_text(json.dumps(out, indent=2))
    for o in out:
        print(o["hotel"], o["show_rate_model"], round(o["show_rate_mape_model_%"], 2), round(o["show_rate_mape_pooled_mean_%"], 2))
        for k, v in o["rules"].items():
            print("  ", k, round(v["vs_baseline_%"], 2), round(v["walked"], 1))
        for k, v in o["table"].items():
            print("  ", k, round(v["vs_baseline_%"], 2), round(v["walked"], 1))
