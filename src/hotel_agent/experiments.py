"""Research experiments for the 3rd report. Run: python -m hotel_agent.experiments -> reports/experiments.json

E1  Value of the forecast: MILP fed with (a) the selected model, (b) a no-information forecast (training mean),
    (c) the realized demand (oracle), against the show-rate rule.
E2  Statistical uncertainty: 7-day block bootstrap of the daily revenue difference MILP - rule.
E3  Break-even walk cost: walk multiplier at which MILP = rule (linear interpolation of the sensitivity grid).
E4  How often is the limit binding: share of days on which forecast demand is below the recommended limit.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from hotel_agent.backtest import default_params, prepare
from hotel_agent.optimize import make_scenarios, optimize_limits, realized_revenue, show_rate_limits

REP = Path(__file__).resolve().parents[2] / "reports"
HOTELS = ("Resort Hotel", "City Hotel")


def _daily(limits, p, params):
    return realized_revenue(limits, p["gross"], p["show_rate"], params)


def run_hotel(hotel, walk=1.5, n_boot=2000, seed=0):
    p = prepare(hotel)
    params = default_params(p["bookings"], hotel, p["net"], walk)
    variants = {"selected_model": [], "no_information": [], "oracle": [], "rule_show_rate": []}
    binding = []
    for k, f in enumerate(p["folds"]):
        cut, idx, pred = f["cut"], f["test_idx"], f["pred"]
        sr = p["show_rate"].iloc[:cut]
        scen = make_scenarios(f["errs"], sr.to_numpy(), seed=k)
        const = pd.Series(float(p["gross"].iloc[:cut].mean()), index=idx)
        oracle = p["gross"].loc[idx].astype(float)
        lims = {
            "selected_model": optimize_limits(pred, params, scen),
            "no_information": optimize_limits(const, params, scen),
            "oracle": optimize_limits(oracle, params, scen),
            "rule_show_rate": show_rate_limits(idx, params, float(sr.mean())),
        }
        for name, lim in lims.items():
            variants[name].append(_daily(lim, p, params))
        lm = np.asarray(lims["selected_model"], dtype=float)
        binding.append(float((pred.to_numpy() >= lm).mean()))
    res = {name: pd.concat(v) for name, v in variants.items()}
    rev = {n: float(d["revenue"].sum()) for n, d in res.items()}
    walked = {n: float(d["walked"].sum()) for n, d in res.items()}

    diff = (res["selected_model"]["revenue"].to_numpy() - res["rule_show_rate"]["revenue"].to_numpy())
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(len(diff) / 7))
    blocks = [diff[i * 7 : (i + 1) * 7] for i in range(nb)]
    boots = []
    for _ in range(n_boot):
        pick = rng.integers(0, nb, nb)
        boots.append(np.concatenate([blocks[i] for i in pick]).sum())
    base = res["rule_show_rate"]["revenue"].sum()
    lo, hi = np.percentile(boots, [2.5, 97.5]) / base * 100
    return {
        "hotel": hotel, "walk": walk, "days": int(len(diff)), "revenue": rev, "walked": walked,
        "milp_vs_rule_%": 100 * (rev["selected_model"] / rev["rule_show_rate"] - 1),
        "ci95_%": [float(lo), float(hi)],
        "no_info_vs_model_%": 100 * (rev["no_information"] / rev["selected_model"] - 1),
        "oracle_vs_model_%": 100 * (rev["oracle"] / rev["selected_model"] - 1),
        "forecast_ge_limit_share": float(np.mean(binding)),
    }


def break_even():
    df = pd.read_csv(REP / "sensitivity.csv")
    df = df[df.capacity_q == 0.9]
    out = {}
    for h, g in df.groupby("hotel"):
        x, y = g.walk_x_adr.to_numpy(), g["milp_vs_rule_%"].to_numpy()
        be = None
        for i in range(len(x) - 1):
            if y[i] >= 0 > y[i + 1]:
                be = float(x[i] + (0 - y[i]) * (x[i + 1] - x[i]) / (y[i + 1] - y[i]))
                break
        out[h] = be
    return out


if __name__ == "__main__":
    out = {"experiments": [run_hotel(h) for h in HOTELS], "break_even_walk_x": break_even()}
    (REP / "experiments.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
