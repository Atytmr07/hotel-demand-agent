"""A5: simulation with a known show-up law. Run: python -m hotel_agent.simulate [reps] -> reports/sim_results.csv

World: daily demand G_t ~ NegBin(mean = smoothed real gross demand, dispersion fitted on real residuals); each accepted
booking shows up independently with probability p. Policies only see 365 simulated history days, never the true p.
Pre-registration: reports/prereg_sim.md (written before this code was run).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binom, nbinom

from hotel_agent.backtest import default_params
from hotel_agent.data import daily_occupancy, load_bookings
from hotel_agent.optimize import Params, binomial_limit, fast_limit, make_scenarios

REP = Path(__file__).resolve().parents[2] / "reports"
P_GRID = (0.5, 0.6, 0.7, 0.8)
WALK_GRID = (0.5, 1.0, 1.5, 3.0, 5.0, 10.0)
TEST_DAYS, HIST_DAYS = 112, 365
POLICIES = ("milp", "show_rate_rule", "binomial", "oracle", "no_overbooking")


def world(hotel: str):
    """Smoothed demand mean for history + test days and the fitted extra-Poisson dispersion alpha."""
    bk = load_bookings()
    net = daily_occupancy(bk, hotel)
    gross = daily_occupancy(bk, hotel, include_canceled=True).reindex(net.index).astype(float)
    mu = gross.rolling(7, center=True, min_periods=4).mean()
    rel = ((gross - mu) / mu).to_numpy()
    alpha = max(float(np.var(rel) - 1.0 / mu.mean()), 1e-3)  # Var(G) = mu + alpha mu^2
    params = default_params(bk, hotel, net)
    mu_arr = mu.to_numpy()[-(TEST_DAYS + HIST_DAYS):]
    return mu_arr[:HIST_DAYS], mu_arr[HIST_DAYS:], alpha, params


def draw_demand(rng, mu, alpha):
    n = 1.0 / alpha
    return rng.negative_binomial(n, n / (n + mu))


def revenue_vector(params: Params):
    s = np.arange(0, 4 * params.capacity + 1)
    return params.price * np.minimum(s, params.capacity) - params.walk_cost * np.maximum(s - params.capacity, 0)


def oracle_limits(mu_test, alpha, params: Params, p: float):
    """Best limit for the true law: maximise E_G E_{S~Bin(min(L,G),p)} revenue by exact summation."""
    C = params.capacity
    top = 2 * C
    a = np.arange(0, top + 1)
    s = np.arange(0, top + 1)
    R = revenue_vector(params)[: top + 1]
    V = (binom.pmf(s[None, :], a[:, None], p) * R[None, :]).sum(axis=1)  # E revenue given a accepted
    n = 1.0 / alpha
    out = []
    for mu in mu_test:
        pg = nbinom.pmf(a, n, n / (n + mu))
        tail = max(0.0, 1.0 - pg.sum())  # demand beyond `top` is accepted up to the limit
        # W(L) = sum_{g<=L} P(g) V[g] + P(G>L) V[L]; P(G>L) = 1 - cdf(L)
        cum = np.cumsum(pg * V)
        sf = 1.0 - np.cumsum(pg)
        W = cum + np.maximum(sf, 0) * V
        out.append(int(np.argmax(W)))
    return np.array(out)


def run_cell(hotel, p, mu_hist, mu_test, alpha, params0, walks, reps, seed):
    C = params0.capacity
    n_test = len(mu_test)
    rows = []
    # oracle does not depend on the repetition
    orc = {w: oracle_limits(mu_test, alpha, Params(C, params0.price, w * params0.price), p) for w in walks}
    for r in range(reps):
        rng = np.random.default_rng([seed, int(p * 100), r, 0 if hotel[0] == "R" else 1])
        Gh = draw_demand(rng, mu_hist, alpha)
        Sh = rng.binomial(Gh, p)
        qh = Sh / np.maximum(Gh, 1)
        eh = Gh / mu_hist - 1
        scen = make_scenarios(eh, qh, n=40, seed=r)
        p_hat = float(Sh.sum() / max(Gh.sum(), 1))
        G = draw_demand(rng, mu_test, alpha)
        bern = rng.random((n_test, 4 * C + 1)) < p
        cs = np.concatenate([np.zeros((n_test, 1), int), np.cumsum(bern, axis=1)], axis=1)
        rule_L = int(round(C / max(float(qh.mean()), 0.05)))
        for w in walks:
            prm = Params(C, params0.price, w * params0.price)
            Rv = revenue_vector(prm)
            lim = {
                "milp": np.array([fast_limit(g, prm, scen) for g in mu_test]),
                "show_rate_rule": np.full(n_test, rule_L),
                "binomial": np.full(n_test, min(binomial_limit(prm, p_hat), 4 * C)),
                "oracle": orc[w],
                "no_overbooking": np.full(n_test, C),
            }
            for name, L in lim.items():
                acc = np.minimum(L, G)
                shows = cs[np.arange(n_test), np.minimum(acc, 4 * C)]
                rows.append((hotel, p, w, r, name, float(Rv[shows].sum()), float(np.maximum(shows - C, 0).sum())))
    return rows


def summarize(df):
    out = []
    for (h, p, w), g in df.groupby(["hotel", "p", "walk_x"]):
        piv = g.pivot(index="rep", columns="policy", values="revenue")
        walked = g.pivot(index="rep", columns="policy", values="walked")
        base = piv["show_rate_rule"].mean()
        for pol in POLICIES:
            reg = 100 * (piv["oracle"] - piv[pol]) / piv["oracle"]
            d = 100 * (piv[pol] - piv["show_rate_rule"]) / base
            se = d.std(ddof=1) / np.sqrt(len(d))
            out.append(dict(hotel=h, p=p, walk_x=w, policy=pol, revenue=piv[pol].mean(), regret_pct=reg.mean(),
                            vs_rule_pct=d.mean(), vs_rule_lo=d.mean() - 1.96 * se, vs_rule_hi=d.mean() + 1.96 * se,
                            walked=walked[pol].mean(), reps=len(piv)))
    return pd.DataFrame(out)


def main(reps=200, seed=0):
    allrows = []
    for hotel in ("Resort Hotel", "City Hotel"):
        mu_h, mu_t, alpha, params = world(hotel)
        print(hotel, "capacity", params.capacity, "price", round(params.price, 1), "alpha", round(alpha, 4), flush=True)
        for p in P_GRID:
            allrows += run_cell(hotel, p, mu_h, mu_t, alpha, params, WALK_GRID, reps, seed)
            print("  done p =", p, flush=True)
    df = pd.DataFrame(allrows, columns=["hotel", "p", "walk_x", "rep", "policy", "revenue", "walked"])
    res = summarize(df)
    res.to_csv(REP / "sim_results.csv", index=False)
    return res


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
