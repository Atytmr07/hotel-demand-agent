"""Exploratory follow-up to A6 (NOT preregistered): 336 days, equal information for both policies, drift vs. dispersion.
Run: python -m hotel_agent.information "Resort Hotel" [capacity quantile, default 0.9] (and "City Hotel") -> reports/information_<hotel>[_q50].json

A6 had three weaknesses that this module removes: the rule received a 28-day mean show-up rate while the MILP received daily
rates; only 112 days were used, without intervals; and each fold used one draw of 40 scenarios. Here both policies get the same
centre of the show-up rate, the 12 rolling windows are used, and 2,000 scenarios are drawn (plus 20 redraws of 40 for the noise).
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from hotel_agent.backtest import default_params
from hotel_agent.data import daily_occupancy, load_bookings
from hotel_agent.forecast import forecast, mape, select_model, validation_errors
from hotel_agent.optimize import Scenarios, demand_free_limit, fast_limit, realized_revenue
from hotel_agent.rolling_origin import H, N_WIN, block_ci
from hotel_agent.tools import disk_cached

REP = Path(__file__).resolve().parents[2] / "reports"
WALKS = (0.5, 1.0, 1.5, 3.0, 5.0, 10.0)
BIG = 2000


def _fit(q, model):
    return forecast(q, model, H).clip(0.05, 1).to_numpy(), validation_errors(q, model, H, 3)


def prepare(hotel):
    bk = load_bookings()
    net = daily_occupancy(bk, hotel)
    gross = daily_occupancy(bk, hotel, include_canceled=True).reindex(net.index)
    show = (net / gross.clip(lower=1)).clip(upper=1).astype(float)
    first = len(gross) - N_WIN * H
    sm = select_model(show.iloc[:first], H, n_folds=2).best
    cuts = [first + k * H for k in range(N_WIN)]
    with ProcessPoolExecutor(4) as ex:
        fits = list(ex.map(_fit, [show.iloc[:c] for c in cuts], [sm] * N_WIN))
    W = [dict(cut=c, idx=gross.index[c:c + H], qhat=a, qerr=b) for c, (a, b) in zip(cuts, fits)]
    return dict(bk=bk, net=net, gross=gross, show=show, W=W, show_model=sm)


def solve(qs, params):
    """Exact limits for one window. Demand is independent of show-ups, so the limit does not depend on it (Proposition 1).
    `qs` is one scenario vector for the window or a list with one vector per day."""
    f = lambda q: demand_free_limit(params, Scenarios(np.zeros(len(q)), q))
    return [f(q) for q in qs] if isinstance(qs, list) else [f(qs)] * H


def run(hotel, cap_q=0.9):
    P = disk_cached(f"info3_{hotel.split()[0]}", lambda: prepare(hotel))
    out = dict(hotel=hotel, capacity_q=cap_q, capacity=int(np.ceil(P["net"].quantile(cap_q))), show_model=P["show_model"], days=N_WIN * H, walks={})
    show, gross = P["show"], P["gross"]
    qa_all = np.concatenate([show.loc[w["idx"]].to_numpy() for w in P["W"]])
    out["show_mape_%"] = {"forecast": mape(qa_all, np.concatenate([w["qhat"] for w in P["W"]])),
                          "pooled": mape(qa_all, np.concatenate([np.full(H, show.iloc[:w["cut"]].mean()) for w in P["W"]])),
                          "recent28": mape(qa_all, np.concatenate([np.full(H, show.iloc[w["cut"] - 28:w["cut"]].mean()) for w in P["W"]]))}
    out["show_rate_by_window"] = [{"start": str(w["idx"][0].date()), "history_mean": float(show.iloc[:w["cut"]].mean()),
                                   "history_sd": float(show.iloc[:w["cut"]].std()), "realised_mean": float(show.loc[w["idx"]].mean())} for w in P["W"]]
    g_t, q_t = (np.concatenate([x.loc[w["idx"]].to_numpy(float) for w in P["W"]]) for x in (gross, show))
    out["dependence"] = {"corr_test": float(np.corrcoef(g_t, q_t)[0, 1]), "corr_history": float(np.corrcoef(gross.iloc[:P["W"][0]["cut"]], show.iloc[:P["W"][0]["cut"]])[0, 1]),
                         "within_window_sd": float(np.mean([show.loc[w["idx"]].std() for w in P["W"]])), "history_sd": float(np.mean([show.iloc[:w["cut"]].std() for w in P["W"]]))}
    out["share_net_above_capacity"] = float(np.mean(g_t * q_t > out["capacity"]))
    for walk in WALKS if cap_q == 0.9 else (0.5, 1.5, 3.0):
        params = replace(default_params(P["bk"], hotel, P["net"], walk), capacity=out["capacity"])
        C, res, capped, redraw = params.capacity, {}, {}, [[] for _ in range(20)]

        def add(name, w, lims):
            capped.setdefault(name, []).extend(np.asarray(lims) >= 2 * C)
            res.setdefault(name, []).append(realized_revenue(pd.Series(lims, index=w["idx"]), gross, show, params))

        for k, w in enumerate(P["W"]):
            rng = np.random.default_rng([7, k])
            hist, qa = show.iloc[:w["cut"]].to_numpy(), show.loc[w["idx"]].to_numpy()
            pool = np.clip(rng.choice(hist, BIG), 0.05, 1)
            rec = np.clip(rng.choice(hist[-28:], BIG), 0.05, 1)
            noise = rng.choice(w["qerr"], BIG)
            m, r, a = hist.mean(), hist[-28:].mean(), qa.mean()
            one = np.ones(BIG)
            milp = {"pooled": pool, "recent28": rec,
                    "forecast": [np.clip(q * (1 + noise), 0.05, 1) for q in w["qhat"]],
                    "oracle_daily": [q * one for q in np.clip(qa, 0.05, 1)],
                    # 2 x 2: centre (history | realised window mean) x spread (historical | none)
                    "centre_history_nospread": m * one,
                    "centre_actual_spread": np.clip(pool * a / m, 0.05, 1),
                    "centre_actual_nospread": a * one}
            for n, qs in milp.items():
                add("milp_" + n, w, solve(qs, params))
            # history days kept as (demand, show-up) pairs, so their dependence enters the scenarios
            for n, a0 in (("paired", 0), ("paired_recent28", w["cut"] - 28)):
                gh = gross.iloc[a0:w["cut"]].to_numpy(float)
                add("milp_" + n, w, [fast_limit(1.0, params, Scenarios(gh - 1, np.clip(show.iloc[a0:w["cut"]].to_numpy(), 0.05, 1)))] * H)
            add("accept_all", w, [10 ** 6] * H)
            for n, c in {"pooled": np.full(H, m), "recent28": np.full(H, r), "forecast": w["qhat"],
                         "forecast_debiased": np.clip(w["qhat"] * (1 + w["qerr"].mean()), 0.05, 1), "forecast_mean": np.full(H, w["qhat"].mean()), "oracle_daily": np.clip(qa, 0.05, 1), "centre_actual": np.full(H, a)}.items():
                add("rule_" + n, w, np.rint(C / c))
            if walk == 1.5:
                for s in range(20):
                    rs = np.random.default_rng([99, s, k])
                    lim = solve(np.clip(rs.choice(hist, 40), 0.05, 1), params)
                    redraw[s].append(realized_revenue(pd.Series(lim, index=w["idx"]), gross, show, params)["revenue"].sum())
        full = {n: pd.concat(v) for n, v in res.items()}
        base = full["rule_pooled"]["revenue"].to_numpy()

        def cmp(x, y):
            d = full[x]["revenue"].to_numpy() - full[y]["revenue"].to_numpy()
            b = full[y]["revenue"].sum()
            return [float(100 * d.sum() / b), *block_ci(d, b)]

        o = {"info_gain_rule": {n: cmp("rule_" + n, "rule_pooled") for n in ("recent28", "forecast", "oracle_daily")},
             "cap_share": {n: float(np.mean(v)) for n, v in capped.items()},
             "equal_info_debiased": cmp("milp_forecast", "rule_forecast_debiased"),
             "paired_vs_rule": {"pooled": cmp("milp_paired", "rule_pooled"), "recent28": cmp("milp_paired_recent28", "rule_recent28")},
             "paired_vs_independent": {"pooled": cmp("milp_paired", "milp_pooled"), "recent28": cmp("milp_paired_recent28", "milp_recent28")},
             "milp_forecast_vs_rule_recent28": cmp("milp_forecast", "rule_recent28"),
             "vs_pooled_rule": {n: cmp(n, "rule_pooled") for n in full}, "walked": {n: float(v["walked"].sum()) for n, v in full.items()},
             "accepted": {n: float(v["accepted"].sum()) for n, v in full.items()},
             "equal_info": {n: cmp("milp_" + n, "rule_" + n) for n in ("pooled", "recent28", "forecast", "oracle_daily")},
             "info_gain_milp": {n: cmp("milp_" + n, "milp_pooled") for n in ("recent28", "forecast", "oracle_daily",
                                                                            "centre_history_nospread", "centre_actual_spread", "centre_actual_nospread")}}
        if walk == 1.5:
            v = 100 * (np.array([sum(x) for x in redraw]) / base.sum() - 1)
            o["redraw40_vs_rule"] = {"mean": float(v.mean()), "sd": float(v.std(ddof=1)), "min": float(v.min()), "max": float(v.max())}
        out["walks"][str(walk)] = o
    return out


if __name__ == "__main__":
    h, cq = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.9
    o = run(h, cq)
    (REP / f"information_{h.split()[0].lower()}{'' if cq == 0.9 else f'_q{100 * cq:.0f}'}.json").write_text(json.dumps(o, indent=1))
    print(h, o["show_model"], o["show_mape_%"])
    for w, d in o["walks"].items():
        print("walk", w)
        for sec in ("vs_pooled_rule", "equal_info", "info_gain_milp", "info_gain_rule"):
            print(" ", sec, {k: [round(x, 1) for x in v] for k, v in d[sec].items()})
        print("  walked", {k: round(v) for k, v in d["walked"].items()}, d.get("redraw40_vs_rule"))
        print("  paired", d["paired_vs_rule"], d["paired_vs_independent"], round(d["walked"]["milp_paired"]))
        print("  cap", {k: round(v, 2) for k, v in d["cap_share"].items() if v}, "debiased", d["equal_info_debiased"], "milp fc vs recent rule", d["milp_forecast_vs_rule_recent28"])
