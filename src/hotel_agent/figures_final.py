"""Figures and tables for the final paper: simulation, rolling origin, show-rate information, baselines.
Run: python -m hotel_agent.figures_final -> reports/r3_sim_regret.png, r3_rolling.png, r3_h2.png, baselines.csv
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from hotel_agent import compare_agents as ca

REP = Path(__file__).resolve().parents[2] / "reports"
BLUE, ORANGE, GREEN, PINK, GREY = "#0072B2", "#D55E00", "#009E73", "#CC79A7", "#8a97a8"
PCOL = {0.5: GREY, 0.6: BLUE, 0.7: GREEN, 0.8: ORANGE}


def fig_sim(path=REP / "r3_sim_regret.png"):
    ca._style()
    d = pd.read_csv(REP / "sim_results.csv")
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.4), sharey=True)
    for ax, h in zip(axs, ("Resort Hotel", "City Hotel")):
        for p, c in PCOL.items():
            g = d[(d.hotel == h) & (d.policy == "milp") & (d.p == p)].sort_values("walk_x")
            ax.errorbar(g.walk_x, g.vs_rule_pct, yerr=[g.vs_rule_pct - g.vs_rule_lo, g.vs_rule_hi - g.vs_rule_pct],
                        marker="o", ms=4, lw=1.6, capsize=2, color=c, label=f"p = {p}")
        ax.axhline(0, color="#333333", lw=0.9, ls="--")
        ax.set_xscale("log")
        ax.set_xticks([0.5, 1, 1.5, 3, 5, 10])
        ax.set_xticklabels(["0.5", "1", "1.5", "3", "5", "10"])
        ax.set_title(h.replace(" Hotel", ""), fontsize=10)
        ax.set_xlabel("Assumed walk cost (x room price)")
        ax.grid(alpha=0.3, lw=0.5)
    axs[0].set_ylabel("MILP revenue vs. show-rate rule (%)")
    axs[0].legend(frameon=False, fontsize=8, title="true show-up prob.", title_fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def fig_rolling(path=REP / "r3_rolling.png"):
    ca._style()
    d = pd.read_csv(REP / "rolling_origin.csv")
    d = d[d.subset == "all"]
    fig, ax = plt.subplots(figsize=(6.6, 3.5))
    walks = sorted(d.walk_x.unique())
    x = np.arange(len(walks))
    for i, (h, c) in enumerate((("Resort Hotel", BLUE), ("City Hotel", ORANGE))):
        g = d[d.hotel == h].sort_values("walk_x")
        ax.bar(x + (i - 0.5) * 0.36, g.milp_vs_rule_pct, 0.34, color=c, label=h.replace(" Hotel", ""),
               yerr=[g.milp_vs_rule_pct - g.ci_lo, g.ci_hi - g.milp_vs_rule_pct], capsize=3, ecolor="#222222")
    ax.axhline(0, color="#333333", lw=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([str(w) for w in walks])
    ax.set_xlabel("Assumed walk cost (x room price)")
    ax.set_ylabel("MILP vs. show-rate rule (%), 336 days")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.3, lw=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def fig_h2(path=REP / "r3_h2.png"):
    ca._style()
    data = json.loads((REP / "h2_cancellation.json").read_text())
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.3), sharey=True)
    labels = {"pooled_history": "pooled\nhistory", "forecast": "show-rate\nforecast", "oracle": "oracle"}
    for ax, o in zip(axs, data):
        for i, (d, c) in enumerate((("model_forecast", BLUE), ("oracle", GREEN))):
            vals = [o["table"][f"{d}|{s}"]["vs_baseline_%"] for s in labels]
            ax.bar(np.arange(3) + (i - 0.5) * 0.36, vals, 0.34, color=c, label=("demand: " + ("model forecast" if i == 0 else "oracle")))
        ax.set_xticks(range(3))
        ax.set_xticklabels(labels.values(), fontsize=8)
        ax.set_title(o["hotel"].replace(" Hotel", ""), fontsize=10)
        ax.set_xlabel("show-rate information")
        ax.grid(axis="y", alpha=0.3, lw=0.5)
    axs[0].set_ylabel("revenue vs. current system (%)")
    axs[0].set_ylim(-1, 24)
    axs[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def fig_info(path=REP / "r3_info.png"):
    ca._style()
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.7), sharey=True)
    lines = [("milp_pooled", "MILP, all past days", ORANGE, "o", "-"), ("milp_forecast", "MILP, show-up forecast", PINK, "s", "-"),
             ("milp_paired", "Paired MILP, all past days", GREEN, "^", "-"), ("rule_recent28", "Rule, last 28 days", BLUE, "D", "--")]
    for ax, h in zip(axs, ("Resort", "City")):
        d = json.loads((REP / f"information_{h.lower()}.json").read_text())["walks"]
        x = [float(k) for k in d]
        for n, lab, c, mk, ls in lines:
            v = np.array([d[k]["vs_pooled_rule"][n] for k in d])
            ax.plot(x, v[:, 0], marker=mk, ms=4, lw=1.6, ls=ls, color=c, label=lab)
            ax.fill_between(x, v[:, 1], v[:, 2], color=c, alpha=0.13, lw=0)
        ax.axhline(0, color="#333333", lw=0.9)
        ax.set_xscale("log")
        ax.set_xticks([0.5, 1, 1.5, 3, 5, 10])
        ax.set_xticklabels(["0.5", "1", "1.5", "3", "5", "10"])
        ax.minorticks_off()
        ax.set_title(h, fontsize=10)
        ax.set_xlabel("Assumed walk cost (x room price)")
        ax.grid(alpha=0.3, lw=0.5)
    axs[0].set_ylabel("Revenue vs. rule, all past days (%)")
    axs[0].legend(frameon=False, fontsize=7.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def fig_dependence(path=REP / "r3_dependence.png"):
    from hotel_agent.data import load_bookings
    from hotel_agent.robustness import N_WIN, H, series
    ca._style()
    bk = load_bookings()
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.4), sharey=True)
    for ax, h in zip(axs, ("Resort Hotel", "City Hotel")):
        net, gross, show = series(bk, h)
        g, q = gross.iloc[-N_WIN * H:], show.iloc[-N_WIN * H:]
        ax.scatter(g, q, s=11, color=BLUE, alpha=0.55, lw=0)
        x = np.linspace(g.min(), g.max(), 200)
        for cq, c, ls in ((0.9, ORANGE, "-"), (0.5, GREEN, "--")):
            C = int(np.ceil(net.quantile(cq)))
            y = C / x
            ax.plot(x[y <= 1], y[y <= 1], color=c, ls=ls, lw=1.6, label=f"{100 * cq:.0f}th percentile ({C} rooms)")
        ax.set_ylim(0.2, 1.02)
        ax.set_title(f"{h.replace(' Hotel', '')} (correlation {np.corrcoef(g, q)[0, 1]:.2f})".replace("-", "\u2212"), fontsize=10)
        ax.set_xlabel("Gross demand (bookings per night)")
        ax.legend(frameon=False, fontsize=7.5, loc="lower left", title="Assumed capacity", title_fontsize=7.5)
        ax.grid(alpha=0.3, lw=0.5)
    axs[0].set_ylabel("Show-up rate")
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def baselines_csv(path=REP / "baselines.csv"):
    s = pd.read_csv(REP / "sim_results.csv")
    s = s[s.policy.isin(["binomial", "milp"])]
    sim = s.pivot_table(index=["hotel", "p", "walk_x"], columns="policy", values="vs_rule_pct").reset_index()
    sim.insert(0, "source", "simulation")
    r = pd.read_csv(REP / "rolling_origin.csv")
    r = r[r.subset == "all"][["hotel", "walk_x", "milp_vs_rule_pct", "binomial_vs_rule_pct"]]
    r = r.rename(columns={"milp_vs_rule_pct": "milp", "binomial_vs_rule_pct": "binomial"})
    r.insert(0, "source", "real_rolling_336d")
    r["p"] = np.nan
    pd.concat([sim, r], ignore_index=True).to_csv(path, index=False)


if __name__ == "__main__":
    fig_sim(); fig_rolling(); fig_h2(); fig_info(); fig_dependence(); baselines_csv()
