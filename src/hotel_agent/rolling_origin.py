"""A7: rolling-origin evaluation, 12 consecutive 28-day windows. Run: python -m hotel_agent.rolling_origin
Pre-registration: reports/prereg_rolling.md. Output: reports/rolling_origin.csv, reports/rolling_origin.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from hotel_agent.backtest import default_params
from hotel_agent.data import daily_occupancy, load_bookings
from hotel_agent.forecast import forecast, select_model, validation_errors
from hotel_agent.optimize import Params, binomial_limit, fast_limits, make_scenarios, realized_revenue

REP = Path(__file__).resolve().parents[2] / "reports"
HOTELS = ("Resort Hotel", "City Hotel")
WALKS = (0.5, 1.5, 3.0)
N_WIN, H = 12, 28


def block_ci(diff, base, n_boot=2000, seed=0):
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(len(diff) / 7))
    blocks = [diff[i * 7:(i + 1) * 7] for i in range(nb)]
    boots = [np.concatenate([blocks[i] for i in rng.integers(0, nb, nb)]).sum() for _ in range(n_boot)]
    lo, hi = np.percentile(boots, [2.5, 97.5]) / base * 100
    return float(lo), float(hi)


def run_hotel(hotel):
    bk = load_bookings()
    net = daily_occupancy(bk, hotel)
    gross = daily_occupancy(bk, hotel, include_canceled=True).reindex(net.index)
    show = (net / gross.clip(lower=1)).clip(upper=1)
    first = len(gross) - N_WIN * H
    model = select_model(gross.iloc[:first], H, n_folds=2).best
    folds = []
    for k in range(N_WIN):
        cut = first + k * H
        tr = gross.iloc[:cut]
        folds.append((cut, gross.index[cut:cut + H], forecast(tr, model, H).clip(lower=0), validation_errors(tr, model, H, 3)))
    rows = []
    for w in WALKS:
        params = default_params(bk, hotel, net, w)
        per = {n: [] for n in ("milp", "show_rate_rule", "binomial", "no_overbooking")}
        for k, (cut, idx, pred, errs) in enumerate(folds):
            sr = show.iloc[:cut]
            scen = make_scenarios(errs, sr.to_numpy(), seed=k)
            p_hat = float(net.iloc[:cut].sum() / max(gross.iloc[:cut].sum(), 1))
            lims = {
                "milp": fast_limits(pred, params, scen),
                "show_rate_rule": pd.Series(int(round(params.capacity / float(sr.mean()))), index=idx),
                "binomial": pd.Series(min(binomial_limit(params, p_hat), 4 * params.capacity), index=idx),
                "no_overbooking": pd.Series(params.capacity, index=idx),
            }
            for n, l in lims.items():
                r = realized_revenue(l, gross, show, params)
                r["window"] = k
                per[n].append(r)
        res = {n: pd.concat(v) for n, v in per.items()}
        base = res["show_rate_rule"]["revenue"].sum()
        diff = res["milp"]["revenue"].to_numpy() - res["show_rate_rule"]["revenue"].to_numpy()
        summer = res["milp"].index.month.isin([6, 7, 8, 9])
        for name, sel in (("all", np.ones(len(diff), bool)), ("summer", summer), ("rest", ~summer)):
            b = res["show_rate_rule"]["revenue"].to_numpy()[sel].sum()
            lo, hi = block_ci(diff[sel], b)
            rows.append(dict(hotel=hotel, walk_x=w, subset=name, days=int(sel.sum()), model=model,
                             milp_vs_rule_pct=100 * diff[sel].sum() / b, ci_lo=lo, ci_hi=hi,
                             binomial_vs_rule_pct=100 * (res["binomial"]["revenue"].to_numpy()[sel].sum() / b - 1),
                             milp_vs_none_pct=100 * (res["milp"]["revenue"].to_numpy()[sel].sum() / res["no_overbooking"]["revenue"].to_numpy()[sel].sum() - 1),
                             milp_walked=float(res["milp"]["walked"].to_numpy()[sel].sum()),
                             rule_walked=float(res["show_rate_rule"]["walked"].to_numpy()[sel].sum())))
        if w == 1.5:  # window-level detail for the figure
            wins = pd.DataFrame({"window": res["milp"]["window"].to_numpy(), "diff": diff}).groupby("window")["diff"].sum()
            rows.append(dict(hotel=hotel, walk_x=w, subset="windows",
                             windows_milp_better=int((wins > 0).sum()), windows=int(len(wins))))
    return rows


if __name__ == "__main__":
    rows = [r for h in HOTELS for r in run_hotel(h)]
    df = pd.DataFrame(rows)
    df.to_csv(REP / "rolling_origin.csv", index=False)
    pd.set_option("display.width", 220)
    print(df.round(2).to_string())
