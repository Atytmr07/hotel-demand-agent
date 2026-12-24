"""Optimizasyon ajanının çekirdeği: günlük rezervasyon limitini (overbooking) MILP ile seçer.

Her gün t için tamsayı limit L_t seçilir. Senaryo s'de (talep hatası e_s, gelme oranı q_s):
  kabul edilen   a_s = min(L, G_t * (1 + e_s))      (G_t: tahmin edilen brüt rezervasyon talebi)
  gelen misafir  S_s = a_s * q_s
  satılan oda    sold_s = min(S_s, C),  yürütülen (walk) walked_s = max(S_s - C, 0)
Amaç: ortalama (price * sold - walk_cost * walked) enbüyükleme.
min() ifadesi senaryo başına ikili değişkenle (big-M) tam olarak modellenir.

Varsayımlar (kapasite, fiyat, walk maliyeti) veri setinde yoktur, `Params` ile açıkça verilir.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
import pulp


@dataclass(frozen=True)
class Params:
    capacity: int  # oda sayısı (varsayım)
    price: float  # oda-gecesi geliri (ADR'den)
    walk_cost: float  # overbooking'de misafiri başka otele gönderme maliyeti (oda-gecesi başına)


@dataclass
class Scenarios:
    demand_err: np.ndarray  # göreli talep hatası e_s
    show_rate: np.ndarray  # gelme oranı q_s (1 - iptal oranı)


def make_scenarios(
    demand_errors: np.ndarray, show_rates: np.ndarray, n: int = 40, seed: int = 0
) -> Scenarios:
    """Geçmiş hata ve gelme oranı gözlemlerinden n eşleşmiş senaryo çeker."""
    rng = np.random.default_rng(seed)
    e = rng.choice(np.asarray(demand_errors, float), size=n)
    q = rng.choice(np.asarray(show_rates, float), size=n)
    return Scenarios(np.clip(e, -0.9, 2.0), np.clip(q, 0.05, 1.0))


def _solve_day(g: float, params: Params, scenarios: Scenarios, time_limit: int) -> int:
    """Tek günün MILP'i. Günler birbirinden bağımsız olduğundan ayrı çözmek sonucu değiştirmez."""
    C = params.capacity
    S = len(scenarios.demand_err)
    M = 2 * C  # L <= 2C olduğundan talebi 2C'de kırpmak min(L, G) sonucunu değiştirmez
    prob = pulp.LpProblem("overbooking", pulp.LpMaximize)
    L = pulp.LpVariable("L", 0, 2 * C, cat="Integer")
    obj = []
    for s in range(S):
        G_s = min(float(g) * (1 + scenarios.demand_err[s]), M)
        q = scenarios.show_rate[s]
        a = pulp.LpVariable(f"a_{s}", 0, M)
        z = pulp.LpVariable(f"z_{s}", cat="Binary")  # 1: limit bağlayıcı (a = L)
        sold = pulp.LpVariable(f"sold_{s}", 0, C)
        walked = pulp.LpVariable(f"walk_{s}", 0)
        # a = min(L, G_s)
        prob += a <= L
        prob += a <= G_s
        prob += a >= L - M * (1 - z)
        prob += a >= G_s - M * z
        # sold = min(a*q, C), walked = max(a*q - C, 0)
        prob += sold <= a * q
        prob += walked >= a * q - C
        obj.append(params.price * sold - params.walk_cost * walked)
    prob += pulp.lpSum(obj) / S
    prob.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=time_limit))
    if pulp.LpStatus[prob.status] != "Optimal":
        raise RuntimeError(f"MILP optimal değil: {pulp.LpStatus[prob.status]}")
    return int(round(L.value()))


def optimize_limits(
    gross_forecast: pd.Series, params: Params, scenarios: Scenarios, time_limit: int = 60
) -> pd.Series:
    """Her gün için rezervasyon limitini döndürür (tamsayı)."""
    limits = {t: _solve_day(g, params, scenarios, time_limit) for t, g in gross_forecast.items()}
    return pd.Series(limits, name="limit")


# ---- exact fast solver ----
def expected_objective(g, params: Params, scenarios: Scenarios, limits: np.ndarray) -> np.ndarray:
    """Scenario-average revenue of every candidate limit (vectorised); same objective as the MILP."""
    C = params.capacity
    G = np.minimum(float(g) * (1 + scenarios.demand_err), 2 * C)[:, None]  # (S, 1)
    a = np.minimum(limits[None, :], G)
    shows = a * scenarios.show_rate[:, None]
    rev = params.price * np.minimum(shows, C) - params.walk_cost * np.maximum(shows - C, 0)
    return rev.mean(axis=0)


def demand_free_limit(params: Params, scenarios: Scenarios) -> int:
    """Optimal limit when demand never binds. Revenue is concave in accepted bookings, so if demand is independent of
    show-ups this limit is optimal for EVERY demand distribution (Proposition 1 in the paper)."""
    limits = np.arange(0, 2 * params.capacity + 1, dtype=float)
    free = Scenarios(np.zeros(len(scenarios.show_rate)), scenarios.show_rate)
    return int(np.argmax(expected_objective(2 * params.capacity, params, free, limits)))


def fast_limit(g, params: Params, scenarios: Scenarios, tie: str = "demand_free", _free: int | None = None) -> int:
    """The MILP has one integer variable L in [0, 2C], so enumerating L gives the same optimum.

    When no demand scenario reaches the limit, many limits are optimal. The default takes the one closest to the
    demand-free limit; tie="smallest" (used in the first version) caps bookings at the largest demand scenario and so
    turns bookings away whenever demand exceeds the forecast, although nothing in the objective asks for that.
    """
    limits = np.arange(0, 2 * params.capacity + 1, dtype=float)
    obj = expected_objective(g, params, scenarios, limits)
    ties = np.flatnonzero(obj >= obj.max() - 1e-9 * max(1.0, abs(obj.max())))
    if tie == "smallest" or len(ties) == 1:
        return int(ties[0])
    free = demand_free_limit(params, scenarios) if _free is None else _free
    return int(ties[np.argmin(np.abs(ties - free))])


def fast_limits(gross_forecast: pd.Series, params: Params, scenarios: Scenarios, tie: str = "demand_free") -> pd.Series:
    free = demand_free_limit(params, scenarios)
    return pd.Series({t: fast_limit(g, params, scenarios, tie, free) for t, g in gross_forecast.items()}, name="limit")


def binomial_limit(params: Params, p: float) -> int:
    """Critical-ratio overbooking limit for independent show-up with probability p and unlimited demand.

    Adding one booking changes revenue by price if shows < C and by -walk_cost otherwise, and it shows with probability p,
    so the marginal gain is p*(price*P(S<C) - walk*P(S>=C)); accept while P(Bin(L,p) >= C) <= price/(price+walk).
    """
    from scipy.stats import binom

    crit = params.price / (params.price + params.walk_cost)
    L = params.capacity
    while binom.sf(params.capacity - 1, L + 1, p) <= crit and L < 4 * params.capacity:
        L += 1
    return int(L)


# ---- karşılaştırma politikaları ----
def no_overbooking_limits(index: pd.DatetimeIndex, params: Params) -> pd.Series:
    return pd.Series(params.capacity, index=index, name="limit")


def rule_limits(index: pd.DatetimeIndex, params: Params, pct: float = 0.10) -> pd.Series:
    return pd.Series(int(round(params.capacity * (1 + pct))), index=index, name="limit")


def show_rate_limits(index: pd.DatetimeIndex, params: Params, mean_show_rate: float) -> pd.Series:
    """Sektörde yaygın kural: limit = kapasite / ortalama gelme oranı (her gün aynı)."""
    return pd.Series(int(round(params.capacity / mean_show_rate)), index=index, name="limit")


def realized_revenue(
    limits: pd.Series, gross_actual: pd.Series, show_rate_actual: pd.Series, params: Params
) -> pd.DataFrame:
    """Gerçekleşen günlük gelir: kabul = min(limit, gerçek talep), gelen = kabul * gerçek gelme oranı."""
    accepted = np.minimum(limits, gross_actual.loc[limits.index])
    shows = accepted * show_rate_actual.loc[limits.index]
    sold = np.minimum(shows, params.capacity)
    walked = np.maximum(shows - params.capacity, 0)
    return pd.DataFrame(
        {
            "accepted": accepted,
            "shows": shows,
            "walked": walked,
            "revenue": params.price * sold - params.walk_cost * walked,
        }
    )
