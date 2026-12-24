"""Tools the hotel revenue agent can call. Each one validates its input and returns a plain dict.

The agent (rule-based or LLM) never computes numbers itself: every figure in an answer comes from one of these functions.
"""
import hashlib
import os
import pickle
from functools import lru_cache
from pathlib import Path

import pandas as pd

from hotel_agent import backtest as bt
from hotel_agent.data import daily_occupancy, load_bookings
from hotel_agent.forecast import forecast, select_model, validation_errors
from hotel_agent.optimize import Scenarios, fast_limit, fast_limits, make_scenarios

HOTELS = {"resort": "Resort Hotel", "city": "City Hotel"}
REPORTS = Path(__file__).resolve().parents[2] / "reports"
MAX_WALK_MULTIPLIER = 20.0
CACHE_DIR = Path(__file__).resolve().parents[2] / ".cache"
CACHE_VERSION = "v2"  # bump when forecast/backtest code changes


def _data_stamp() -> str:
    from hotel_agent.data import RAW_PATH

    st = RAW_PATH.stat()
    return hashlib.md5(f"{CACHE_VERSION}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:10]


def disk_cached(name: str, compute):
    """Pickle `compute()` under .cache/ (keyed by data file and CACHE_VERSION). Set HOTEL_AGENT_NO_CACHE=1 to disable."""
    if os.environ.get("HOTEL_AGENT_NO_CACHE"):
        return compute()
    path = CACHE_DIR / f"{name}_{_data_stamp()}.pkl"
    if path.exists():
        try:
            return pickle.loads(path.read_bytes())
        except Exception:  # corrupt cache -> recompute
            pass
    out = compute()
    try:
        CACHE_DIR.mkdir(exist_ok=True)
        path.write_bytes(pickle.dumps(out))
    except OSError:
        pass
    return out


class ToolInputError(ValueError):
    """Raised when the agent passes an argument outside the allowed range."""


def normalize_hotel(hotel: str) -> str:
    key = str(hotel).strip().lower().replace(" hotel", "")
    if key not in HOTELS:
        raise ToolInputError(f"hotel must be one of {sorted(HOTELS)}, got {hotel!r}")
    return HOTELS[key]


def _check_walk(walk_multiplier: float) -> float:
    w = float(walk_multiplier)
    if not 0 < w <= MAX_WALK_MULTIPLIER:
        raise ToolInputError(f"walk_multiplier must be in (0, {MAX_WALK_MULTIPLIER}], got {w}")
    return w


@lru_cache(maxsize=None)
def _series(hotel: str):
    bookings = load_bookings()
    net = daily_occupancy(bookings, hotel)
    gross = daily_occupancy(bookings, hotel, include_canceled=True).reindex(net.index)
    show = (net / gross.clip(lower=1)).clip(upper=1)
    return bookings, net, gross, show


@lru_cache(maxsize=None)
def _selection(hotel: str, kind: str):
    _, net, gross, _ = _series(hotel)
    return disk_cached(f"sel_{kind}_{hotel.split()[0]}", lambda: select_model(net if kind == "net" else gross))


@lru_cache(maxsize=None)
def _prepared(hotel: str):
    return disk_cached(f"prep_{hotel.split()[0]}", lambda: bt.prepare(hotel))


def get_forecast(hotel: str, horizon_days: int = 28) -> dict:
    """Forecast occupied rooms per day for the next `horizon_days` (1-28) days after the last day in the data."""
    hotel = normalize_hotel(hotel)
    if not 1 <= int(horizon_days) <= 28:
        raise ToolInputError("horizon_days must be between 1 and 28")
    _, net, _, _ = _series(hotel)
    sel = _selection(hotel, "net")
    fc = forecast(net, sel.best, int(horizon_days))
    return {
        "hotel": hotel,
        "model": sel.best,
        "validation_mape_pct": round(float(sel.scores.loc[sel.best, "MAPE"]), 2),
        "model_scores_mape": {m: round(float(v), 2) for m, v in sel.scores["MAPE"].items()},
        "period": [str(fc.index[0].date()), str(fc.index[-1].date())],
        "mean_rooms": round(float(fc.mean()), 1),
        "peak_rooms": round(float(fc.max()), 1),
        "peak_date": str(fc.idxmax().date()),
        "last_data_day": str(net.index[-1].date()),
    }


def recommend_limits(hotel: str, walk_multiplier: float = 1.5) -> dict:
    """Recommend daily booking limits (overbooking) for the 28 days after the last day in the data, using the MILP."""
    hotel = normalize_hotel(hotel)
    w = _check_walk(walk_multiplier)
    bookings, net, gross, show = _series(hotel)
    sel = _selection(hotel, "gross")
    pred = forecast(gross, sel.best, 28).clip(lower=0)
    errs = validation_errors(gross, sel.best, 28, n_folds=3)
    params = bt.default_params(bookings, hotel, net, walk_multiplier=w)
    limits = disk_cached(f"limits_{hotel.split()[0]}_{w}", lambda: fast_limits(pred, params, make_scenarios(errs, show.to_numpy())))
    over = limits - params.capacity
    # the two alternatives that did better in the paper: past days kept as (demand, show-up) pairs, and the rule on the last 28 days
    paired = fast_limit(1.0, params, Scenarios(gross.to_numpy(float) - 1, show.clip(0.05, 1).to_numpy(float)))
    recent_rule = int(round(params.capacity / float(show.iloc[-28:].mean())))
    return {
        "hotel": hotel,
        "model": sel.best,
        "period": [str(limits.index[0].date()), str(limits.index[-1].date())],
        "capacity_assumed": params.capacity,
        "room_price_usd": round(params.price, 1),
        "walk_cost_usd": round(params.walk_cost, 1),
        "walk_multiplier": w,
        "mean_limit": round(float(limits.mean()), 1),
        "max_limit": int(limits.max()),
        "mean_overbooking_rooms": round(float(over.mean()), 1),
        "days_overbooked": int((over > 0).sum()),
        "paired_milp_limit": paired,
        "rule_last_28_days_limit": recent_rule,
        "first_7_limits": [int(v) for v in limits.iloc[:7]],
    }


def compare_policies(hotel: str, walk_multiplier: float = 1.5) -> dict:
    """Backtest (last 112 days): realized revenue of the MILP vs. three baseline policies."""
    hotel = normalize_hotel(hotel)
    w = _check_walk(walk_multiplier)
    prep = _prepared(hotel)
    params = bt.default_params(prep["bookings"], hotel, prep["net"], walk_multiplier=w)
    model, _, _, summary = disk_cached(f"cmp_{hotel.split()[0]}_{w}", lambda: bt.run_backtest(hotel, params=params, prepared=prep))
    return {
        "hotel": hotel,
        "forecast_model": model,
        "walk_multiplier": w,
        "capacity_assumed": params.capacity,
        "revenue_vs_no_overbooking_pct": {k: round(float(v), 1) for k, v in summary["revenue_vs_no_overbooking_%"].items()},
        "guests_walked": {k: round(float(v), 1) for k, v in summary["walked"].items()},
        "milp_vs_show_rate_rule_pct": round(100 * (summary.loc["optimized", "revenue"] / summary.loc["rule_show_rate", "revenue"] - 1), 1),
    }


def sensitivity_table(hotel: str) -> dict:
    """How the MILP's revenue compares with the show-rate rule for different walk costs (precomputed, capacity quantile 0.9)."""
    hotel = normalize_hotel(hotel)
    path = REPORTS / "sensitivity.csv"
    if not path.exists():
        raise FileNotFoundError("reports/sensitivity.csv is missing; run python -m hotel_agent.sensitivity")
    df = pd.read_csv(path)
    df = df[(df.hotel == hotel) & (df.capacity_q == 0.9)]
    return {
        "hotel": hotel,
        "milp_vs_rule_pct_by_walk_multiplier": {str(r.walk_x_adr): round(float(r["milp_vs_rule_%"]), 1) for _, r in df.iterrows()},
    }


def explain_assumptions() -> dict:
    """List the modelling assumptions behind every number the agent reports."""
    return {
        "assumptions": [
            "The dataset has no hotel capacity; capacity is assumed to be the 90th percentile of net daily occupancy.",
            "Walk cost (cost of relocating an overbooked guest) is assumed to be a multiple of the mean room price, 1.5 by default.",
            "Demand is assumed to be observed independently of capacity.",
            "The cancellation rate in the data is about 40%, so revenue gains are large and are not absolute values for a real hotel.",
            "Forecasts cover the 28 days after the last day in the data (2017-08-31), not arbitrary months.",
            "Only two hotels and about two years of data are used; results do not generalize.",
        ]
    }


TOOLS = {
    "get_forecast": get_forecast,
    "recommend_limits": recommend_limits,
    "compare_policies": compare_policies,
    "sensitivity_table": sensitivity_table,
    "explain_assumptions": explain_assumptions,
}
