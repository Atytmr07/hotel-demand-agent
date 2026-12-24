import numpy as np
import pandas as pd

from hotel_agent.optimize import (
    Params,
    Scenarios,
    optimize_limits,
    realized_revenue,
    rule_limits,
)

P = Params(capacity=100, price=100.0, walk_cost=150.0)


def _idx(n=1):
    return pd.date_range("2017-08-01", periods=n)


def test_certain_show_rate_overbooks_to_capacity_over_q():
    # gelme oranı kesin 0,5 ve talep bol: limit tam olarak C/q = 200 olmalı
    sc = Scenarios(np.zeros(5), np.full(5, 0.5))
    lim = optimize_limits(pd.Series([10_000.0], index=_idx()), P, sc)
    assert lim.iloc[0] == 200


def test_no_overbooking_when_everyone_shows():
    sc = Scenarios(np.zeros(5), np.ones(5))
    lim = optimize_limits(pd.Series([10_000.0], index=_idx()), P, sc)
    assert lim.iloc[0] == 100


def test_uncertain_show_rate_overbooks_less_than_certain_mean():
    # q ∈ {0,4, 0,6}: ortalama 0,5 ama walk cezası yüzünden limit 200'ün altında kalmalı
    sc = Scenarios(np.zeros(4), np.array([0.4, 0.6, 0.4, 0.6]))
    lim = optimize_limits(pd.Series([10_000.0], index=_idx()), P, sc)
    assert 100 < lim.iloc[0] < 200


def _expected_profit(L, g, sc):
    a = np.minimum(L, np.minimum(g * (1 + sc.demand_err), 2 * P.capacity))
    shows = a * sc.show_rate
    return np.mean(P.price * np.minimum(shows, P.capacity) - P.walk_cost * np.maximum(shows - P.capacity, 0))


def test_milp_matches_brute_force_over_all_limits():
    rng = np.random.default_rng(1)
    sc = Scenarios(rng.normal(0, 0.15, 40), rng.uniform(0.45, 0.85, 40))
    for g in (60.0, 120.0, 180.0):
        lim = optimize_limits(pd.Series([g], index=_idx()), P, sc).iloc[0]
        best = max(_expected_profit(L, g, sc) for L in range(0, 2 * P.capacity + 1))
        assert _expected_profit(lim, g, sc) >= best - 1e-6


def test_realized_revenue_walks_guests_above_capacity():
    idx = _idx(2)
    limits = pd.Series([150, 150], index=idx)
    gross = pd.Series([200, 80], index=idx)
    show = pd.Series([1.0, 1.0], index=idx)
    r = realized_revenue(limits, gross, show, P)
    # gün1: kabul 150, gelen 150 -> 100 satış, 50 walk
    assert r.loc[idx[0], "revenue"] == 100 * 100 - 150 * 50
    # gün2: talep 80 < limit -> 80 satış
    assert r.loc[idx[1], "revenue"] == 80 * 100


def test_rule_limits_adds_ten_percent():
    assert rule_limits(_idx(), P).iloc[0] == 110


def test_fast_solver_matches_milp():
    import numpy as np
    from hotel_agent.optimize import Params, expected_objective, fast_limit, make_scenarios, _solve_day

    rng = np.random.default_rng(1)
    scen = make_scenarios(rng.normal(0, 0.2, 200), rng.uniform(0.5, 0.8, 200), n=40, seed=3)
    for g, walk in [(120, 1.5), (190, 1.5), (260, 5.0), (150, 0.5)]:
        params = Params(capacity=100, price=100.0, walk_cost=walk * 100.0)
        lm, lf = _solve_day(g, params, scen, 60), fast_limit(g, params, scen)
        grid = np.array([lm, lf], float)
        vm, vf = expected_objective(g, params, scen, grid)
        assert abs(vm - vf) < 1e-6 * max(1.0, abs(vf))


def test_binomial_limit_is_optimal_for_unlimited_demand():
    import numpy as np
    from scipy.stats import binom
    from hotel_agent.optimize import Params, binomial_limit

    params = Params(capacity=50, price=100.0, walk_cost=150.0)
    p = 0.7
    L = np.arange(50, 130)
    S = np.arange(0, 131)
    val = [sum(binom.pmf(S[S <= l], l, p) * (100 * np.minimum(S[S <= l], 50) - 150 * np.maximum(S[S <= l] - 50, 0))) for l in L]
    assert abs(L[int(np.argmax(val))] - binomial_limit(params, p)) <= 1


def test_optimal_limit_does_not_depend_on_demand_when_independent():
    # Proposition 1: with the full product of demand and show-up scenarios, the demand-free limit stays optimal
    from hotel_agent.optimize import demand_free_limit, expected_objective

    rng = np.random.default_rng(5)
    q = rng.uniform(0.45, 0.85, 40)
    for walk in (50.0, 150.0, 500.0):
        prm = Params(100, 100.0, walk)
        free = demand_free_limit(prm, Scenarios(np.zeros(40), q))
        for spread, g in ((0.1, 120.0), (0.4, 160.0), (0.3, 90.0)):
            e = rng.normal(0, spread, 30)
            sc = Scenarios(np.repeat(e, 40), np.tile(q, 30))
            obj = expected_objective(g, prm, sc, np.arange(0, 201, dtype=float))
            assert obj[free] >= obj.max() - 1e-9 * abs(obj.max())


def test_tie_break_does_not_turn_demand_away():
    from hotel_agent.optimize import fast_limit

    sc = Scenarios(np.zeros(5), np.full(5, 0.5))
    assert fast_limit(120.0, P, sc) == 200  # demand below the limit: any L >= 120 is optimal
    assert fast_limit(120.0, P, sc, tie="smallest") == 120
