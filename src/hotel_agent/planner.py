"""The booking limits used by the web app, their test on the study data, and the data files the app loads.

Both limits come from the hotel's own past nights, each kept as a (bookings, arrivals) pair, as in the paired model of the paper.
"best" is the lowest limit with the highest income, so it never exceeds the most bookings the hotel has ever had for one night.
"careful", offered as an option, is the lowest limit that earns at least 99% of that income, which turns fewer guests away. web/model.js implements the same function; tests compare the two.
Run: python -m hotel_agent.planner -> web/data/samples.json, web/data/evidence.json
"""
import json
from pathlib import Path

import numpy as np

from hotel_agent.backtest import default_params
from hotel_agent.data import HOTELS, load_bookings
from hotel_agent.robustness import boot, series
from hotel_agent.rolling_origin import H, N_WIN

WEB = Path(__file__).resolve().parents[2] / "web" / "data"

CAREFUL = 0.99


def income(limits, bookings, arrivals, rooms: int, walk: float) -> np.ndarray:
    """Mean income per night, in room prices, for each limit. A limit below that night's bookings scales arrivals down."""
    g, a = np.asarray(bookings, float), np.asarray(arrivals, float)
    q = np.divide(a, g, out=np.zeros_like(a), where=g > 0)
    shows = np.minimum(np.asarray(limits, float)[:, None], g[None, :]) * q
    return (np.minimum(shows, rooms) - walk * np.maximum(shows - rooms, 0)).mean(axis=1)


def planner_limit(bookings, arrivals, rooms: int, walk: float, share: float = 1.0) -> int:
    top = int(max(rooms, np.max(bookings)))
    grid = np.arange(rooms, top + 1)
    v = income(grid, bookings, arrivals, rooms, walk)
    return int(grid[np.flatnonzero(v >= share * v.max() - 1e-9)[0]])


def evaluate_policy(bk, hotel, cap_q, walk):
    """Same 12 windows as the paper; every policy uses only nights before the window."""
    net, gross, show = series(bk, hotel)
    C = int(np.ceil(net.quantile(cap_q)))
    first, out, walked = len(gross) - N_WIN * H, {}, {}
    for k in range(N_WIN):
        cut = first + k * H
        g, a = gross.iloc[cut:cut + H].to_numpy(float), net.iloc[cut:cut + H].to_numpy(float)
        lim = {"none": C, "rule": round(C / show.iloc[:cut].mean()), "best": planner_limit(gross.iloc[:cut], net.iloc[:cut], C, walk), "careful": planner_limit(gross.iloc[:cut], net.iloc[:cut], C, walk, CAREFUL), "all": 10 ** 6}
        for n, L in lim.items():
            s = np.minimum(L, g) * a / np.maximum(g, 1)
            out.setdefault(n, []).append(np.minimum(s, C) - walk * np.maximum(s - C, 0))
            walked.setdefault(n, []).append(np.maximum(s - C, 0))
    R = {n: np.concatenate(v) for n, v in out.items()}
    vs = lambda x, y: [round(v, 2) for v in boot(R[x] - R[y], R[y].sum(), 28)]
    return dict(rooms=C, vs_none={n: vs(n, "none") for n in ("rule", "careful", "best", "all")}, vs_rule={n: vs(n, "rule") for n in ("careful", "best", "all")},
                walked_per_100_nights={n: round(100 * float(np.concatenate(v).sum()) / (N_WIN * H), 1) for n, v in walked.items()})


def main():
    bk = load_bookings()
    samples, ev = {}, {}
    for h in HOTELS:
        key = h.split()[0].lower()
        net, gross, _ = series(bk, h)
        p = default_params(bk, h, net)
        samples[key] = dict(rooms=int(np.ceil(net.quantile(0.5))), price=round(p.price), start=str(net.index[0].date()),
                            bookings=[int(x) for x in gross], arrivals=[int(x) for x in net])
        for q in (0.9, 0.7, 0.5):
            for w in (1.5, 3.0):
                ev[f"{key}|{q}|{w}"] = evaluate_policy(bk, h, q, w)
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / "samples.json").write_text(json.dumps(samples, separators=(",", ":")))
    (WEB / "evidence.json").write_text(json.dumps(ev, indent=1))
    for k, v in ev.items():
        print(k, v["rooms"], "rule/none", v["vs_none"]["rule"], "careful/rule", v["vs_rule"]["careful"], "best/rule", v["vs_rule"]["best"], v["walked_per_100_nights"])
    for k, s in samples.items():
        for w in (1.5, 3.0):
            print(k, s["rooms"], s["price"], w, planner_limit(s["bookings"], s["arrivals"], s["rooms"], w), max(s["bookings"]))


if __name__ == "__main__":
    main()
