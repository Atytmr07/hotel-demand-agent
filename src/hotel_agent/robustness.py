"""Exploratory checks added after an internal review (NOT preregistered). Run: python -m hotel_agent.robustness -> reports/robustness.json

1. What the dependence is made of: paired scenarios with show-up rates shuffled within calendar months (seasonal link kept, daily link broken).
2. Whether a demand forecast has value once dependence is modelled: scenarios are the K past days whose demand is closest to the forecast.
3. Whether the results survive removing exact duplicate rows or non-refundable bookings.
4. Block bootstrap with 28-day blocks, the length over which limits are held fixed, next to 7-day blocks.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

from hotel_agent.backtest import default_params
from hotel_agent.data import HOTELS, daily_occupancy, load_bookings
from hotel_agent.forecast import forecast, mape, select_model
from hotel_agent.optimize import Scenarios, demand_free_limit, fast_limit, realized_revenue
from hotel_agent.rolling_origin import H, N_WIN
from hotel_agent.tools import disk_cached

from pathlib import Path

REP = Path(__file__).resolve().parents[2] / "reports"
KS = (28, 56, 112)
N_SHUFFLE = 20


def variants(bk):
    return {"all": bk, "no_duplicates": bk.drop_duplicates(), "no_nonrefundable": bk[bk["deposit_type"] != "Non Refund"]}


def series(bk, hotel):
    net = daily_occupancy(bk, hotel)
    gross = daily_occupancy(bk, hotel, include_canceled=True).reindex(net.index)
    return net, gross, (net / gross.clip(lower=1)).clip(upper=1).astype(float)


def _fc(args):
    y, model = args
    return forecast(y, model, H).clip(lower=0).to_numpy()


def gross_forecasts(hotel):
    _, gross, _ = series(load_bookings(), hotel)
    first = len(gross) - N_WIN * H
    model = select_model(gross.iloc[:first], H, n_folds=2).best
    with ProcessPoolExecutor(6) as ex:
        return model, np.concatenate(list(ex.map(_fc, [(gross.iloc[:first + k * H], model) for k in range(N_WIN)])))


def boot(d, base, block, n=2000):
    rng = np.random.default_rng(0)
    s = d.reshape(-1, block).sum(axis=1)
    return [float(100 * d.sum() / base), *(float(x) for x in np.percentile(s[rng.integers(0, len(s), (n, len(s)))].sum(axis=1), [2.5, 97.5]) / base * 100)]


def evaluate(bk, hotel, cap_q, walk, gfc=None):
    net, gross, show = series(bk, hotel)
    params = replace(default_params(bk, hotel, net, walk), capacity=int(np.ceil(net.quantile(cap_q))))
    C, first = params.capacity, len(gross) - N_WIN * H
    rev = {}

    def add(name, k, lims):
        idx = gross.index[first + k * H:first + (k + 1) * H]
        rev.setdefault(name, []).append(realized_revenue(pd.Series(lims, index=idx, dtype=float), gross, show, params)["revenue"].to_numpy())

    for k in range(N_WIN):
        cut = first + k * H
        g, q = gross.iloc[:cut].to_numpy(float), np.clip(show.iloc[:cut].to_numpy(), 0.05, 1)
        month = gross.index[:cut].to_period("M")
        lim = lambda gg, qq: fast_limit(1.0, params, Scenarios(gg - 1, qq))
        add("rule", k, [round(C / show.iloc[:cut].mean())] * H)
        add("rule_recent28", k, [round(C / show.iloc[cut - 28:cut].mean())] * H)
        add("independent", k, [demand_free_limit(params, Scenarios(np.zeros(cut), q))] * H)
        add("paired", k, [lim(g, q)] * H)
        add("accept_all", k, [10 ** 6] * H)
        if gfc is not None:
            for s in range(N_SHUFFLE):
                rng = np.random.default_rng([5, s, k])
                add(f"month_shuffled_{s}", k, [lim(g, pd.Series(q).groupby(month).transform(rng.permutation).to_numpy())] * H)
            actual = gross.iloc[cut:cut + H].to_numpy(float)
            for K in KS:
                for tag, target in (("forecast", gfc[k * H:(k + 1) * H]), ("true", actual)):
                    near = [np.argsort(np.abs(g - t), kind="stable")[:K] for t in target]
                    add(f"nearest{K}_{tag}_demand", k, [lim(g[i], q[i]) for i in near])
    R = {n: np.concatenate(v) for n, v in rev.items()}
    shuf = [R.pop(f"month_shuffled_{s}") for s in range(N_SHUFFLE)] if gfc is not None else []
    if shuf:
        R["month_shuffled"] = np.mean(shuf, axis=0)
    base = R["rule"].sum()
    cmp = lambda a, b: {f"block{B}": boot(R[a] - R[b], R[b].sum(), B) for B in (7, 28)}
    t = slice(first, None)
    out = dict(capacity=C, corr=float(np.corrcoef(gross.iloc[t], show.iloc[t])[0, 1]), vs_rule={n: cmp(n, "rule") for n in R if n != "rule"},
               paired_vs_independent=cmp("paired", "independent"), paired_vs_recent=cmp("paired", "rule_recent28"))
    if shuf:
        out["month_shuffled_vs_independent"] = cmp("month_shuffled", "independent")
        out["nearest_vs_paired"] = {n: cmp(n, "paired") for n in R if n.startswith("nearest")}
    return out


def dependence(bk, hotel):
    """Correlations over the 336 test days; the within-month value removes the seasonal part."""
    _, gross, show = series(bk, hotel)
    g, q = gross.iloc[-N_WIN * H:].astype(float), show.iloc[-N_WIN * H:]
    m = g.index.to_period("M")
    hi = g >= g.quantile(0.75)
    return dict(pearson=float(g.corr(q)), spearman=float(g.corr(q, method="spearman")),
                within_month=float((g - g.groupby(m).transform("mean")).corr(q - q.groupby(m).transform("mean"))),
                net_vs_gross=float((g * q).corr(g)), show_top_quarter_demand=float(q[hi].mean()), show_bottom_quarter_demand=float(q[g <= g.quantile(0.25)].mean()))


def job(a):
    v, hotel, cq, w, gfc = a
    return evaluate(variants(load_bookings())[v], hotel, cq, w, gfc if v == "all" else None)


if __name__ == "__main__":
    fc = {h: disk_cached(f"grossfc_{h.split()[0]}", lambda h=h: gross_forecasts(h)) for h in HOTELS}
    keys = [(v, h, cq, w) for v in ("all", "no_duplicates", "no_nonrefundable") for h in HOTELS for cq in (0.9, 0.7, 0.5) for w in (1.5, 3.0)]
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(job, [(*k, fc[k[1]][1]) for k in keys]))
    V = variants(load_bookings())
    out = {"rows": {v: {h: int((b.hotel == h).sum()) for h in HOTELS} for v, b in V.items()},
           "dependence": {v: {h: dependence(b, h) for h in HOTELS} for v, b in V.items()},
           "gross_demand_forecast": {h: dict(model=fc[h][0], mape_336=mape(series(V["all"], h)[1].iloc[-N_WIN * H:].to_numpy(float), fc[h][1])) for h in HOTELS},
           "results": {"|".join(map(str, k)): r for k, r in zip(keys, res)}}
    (REP / "robustness.json").write_text(json.dumps(out, indent=1))
    f = lambda c: " ".join(f"{B}:{x[0]:+.1f}({x[1]:.1f},{x[2]:.1f})" for B, x in c.items())
    print(json.dumps({k: out[k] for k in ("rows", "dependence", "gross_demand_forecast")}, indent=0))
    for k, r in out["results"].items():
        print("\n" + k, "C", r["capacity"])
        for n, c in r["vs_rule"].items():
            print("   vs rule", n, f(c))
        print("   paired-ind", f(r["paired_vs_independent"]), "| paired-recent", f(r["paired_vs_recent"]))
        for n, c in r.get("nearest_vs_paired", {}).items():
            print("   vs paired", n, f(c))
