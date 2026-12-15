"""3rd report (docx) and its figures. Run: python -m hotel_agent.build_report3"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from hotel_agent import compare_agents as ca
from hotel_agent.build_report import JOURNAL, NAVY, SLATE, _border, bullets, figure, head, para, table
from hotel_agent.eval_router import evaluate

REP = Path(__file__).resolve().parents[2] / "reports"
BLUE, ORANGE, GREEN, GREY = "#0072B2", "#D55E00", "#009E73", "#8a97a8"
NAVYHEX = "#1F3864"

# Cold-start latencies (seconds) measured on the author's laptop, rules backend, first call in a fresh process.
LATENCY = {"get_forecast (Resort)": 12.1, "recommend_limits (Resort)": 21.8, "recommend_limits (City)": 37.5, "compare_policies (City)": 60.8,
           "sensitivity_table": 0.0, "explain_assumptions": 0.0}
# Backtest, last 112 days: realized revenue vs. no overbooking (%), from the 2nd report.
REVENUE = {"Resort": {"Fixed 10%": 9.8, "Show-rate rule": 37.5, "MILP": 32.4}, "City": {"Fixed 10%": 9.9, "Show-rate rule": 60.4, "MILP": 57.6}}


def fig_architecture(path):
    ca._style()
    fig, ax = plt.subplots(figsize=(6.4, 6.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def box(x, y, w, h, text, fc, bold=False, size=9.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.5", fc=fc, ec="#333333", lw=1.1))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, fontweight="bold" if bold else "normal", color="#111111", linespacing=1.35)

    def arrow(x1, y1, x2, y2, ls="-"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, lw=1.2, color="#333333", linestyle=ls))

    cx, w = 8, 62  # main column
    box(cx, 89, w, 9, "User question (Turkish or English)", "#DCEBF7", bold=True)
    box(cx, 71, w, 13, "Agent\nrules router (default) or optional\nGemini function calling; falls back to rules", "#CFE9DD", bold=True)
    box(cx, 57, w, 9, "Guardrails: scope check, input validation", "#FBE3CC")
    box(cx, 33, w, 19, "Tools (read-only)\nget_forecast  |  recommend_limits\ncompare_policies  |  sensitivity_table\nexplain_assumptions", "#E4E7F5", bold=True)
    box(cx, 11, 29, 16, "Models\nRandom forest, XGBoost,\nARIMA, SARIMA\nMILP (PuLP / CBC)", "#F6EFC9", size=8.8)
    box(cx + 33, 11, 29, 16, "Data\nHotel booking demand\n119,390 bookings\n2 hotels", "#F6EFC9", size=8.8)
    box(76, 38, 23, 9, "Audit log\n(JSONL)", "#EEEEEE", size=8.8)
    arrow(cx + w / 2, 89, cx + w / 2, 84.4)
    arrow(cx + w / 2, 71, cx + w / 2, 66.4)
    arrow(cx + w / 2, 57, cx + w / 2, 52.4)
    arrow(cx + 14.5, 33, cx + 14.5, 27.4)
    arrow(cx + 47.5, 33, cx + 47.5, 27.4)
    arrow(cx + w + 0.4, 42.5, 75.6, 42.5, ls="--")
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_router(path):
    ca._style()
    ev = evaluate()
    ins_ok, ins_n = ev["in_sample"]
    ho_ok, ho_n = ev["held_out"]
    unsafe = ev["held_out_unsafe_misses"]
    safe_miss = ho_n - ho_ok - unsafe
    fig, ax = plt.subplots(figsize=(7, 3.2))
    labels = [f"In-sample (n={ins_n})", f"Held-out (n={ho_n})"]
    correct = [100 * ins_ok / ins_n, 100 * ho_ok / ho_n]
    safe = [0, 100 * safe_miss / ho_n]
    bad = [100 * (ins_n - ins_ok) / ins_n, 100 * unsafe / ho_n]
    ax.barh(labels, correct, color=GREEN, label="correct", edgecolor="white")
    ax.barh(labels, safe, left=correct, color="#E69F00", label="safe miss (no tool run)", edgecolor="white")
    ax.barh(labels, bad, left=[c + s for c, s in zip(correct, safe)], color=ORANGE, label="wrong tool run", edgecolor="white")
    for i, c in enumerate(correct):
        ax.text(c / 2, i, f"{c:.0f}%", ha="center", va="center", color="white", fontweight="bold")
    ax.text(correct[1] + safe[1] / 2, 1, f"{safe[1]:.0f}%", ha="center", va="center", fontweight="bold")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of questions (%)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.28), ncol=3, fontsize=8.5, frameon=False)
    ax.invert_yaxis()
    ax.grid(axis="x", alpha=0.3, color="#9bb0c8", lw=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def fig_revenue(path):
    ca._style()
    pols = ["Fixed 10%", "Show-rate rule", "MILP"]
    cols = [GREY, BLUE, GREEN]
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    w = 0.25
    for i, p in enumerate(pols):
        vals = [REVENUE[h][p] for h in REVENUE]
        bars = ax.bar([j + (i - 1) * w for j in range(2)], vals, w, label=p, color=cols[i], edgecolor="white")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1, f"+{v:.1f}%", ha="center", fontsize=8.5)
    ax.set_xticks(range(2))
    ax.set_xticklabels(list(REVENUE))
    ax.set_ylabel("Realized revenue vs. no overbooking (%)")
    ax.set_ylim(0, 72)
    ax.legend(fontsize=8.5, frameon=False)
    ax.grid(axis="y", alpha=0.3, color="#9bb0c8", lw=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def fig_sensitivity(path):
    ca._style()
    df = pd.read_csv(REP / "sensitivity.csv")
    df = df[df.capacity_q == 0.9]
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    for h, c, m in [("Resort Hotel", BLUE, "o"), ("City Hotel", ORANGE, "s")]:
        g = df[df.hotel == h]
        ax.plot(g.walk_x_adr, g["milp_vs_rule_%"], marker=m, color=c, lw=2, label=h.replace(" Hotel", ""))
    ax.axhline(0, color=NAVYHEX, lw=1, ls="--")
    ax.fill_between([0.3, 12], 0, 5, color="#E3F4EA", zorder=0)
    ax.text(0.45, 3.8, "MILP better than rule", fontsize=8.5, color="#2E7D4F", style="italic")
    ax.set_xscale("log")
    ax.set_xticks([0.5, 1, 1.5, 3, 5, 10])
    ax.set_xticklabels(["0.5", "1", "1.5", "3", "5", "10"])
    ax.set_xlim(0.4, 12)
    ax.set_xlabel("Assumed walk cost (x room price)")
    ax.set_ylabel("MILP revenue vs. show-rate rule (%)")
    ax.legend(frameon=False)
    ax.grid(alpha=0.3, color="#9bb0c8", lw=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def fig_latency(path):
    ca._style()
    names = list(LATENCY)[::-1]
    vals = [LATENCY[n] for n in names]
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    ax.barh(names, vals, color=BLUE, edgecolor="white")
    for i, v in enumerate(vals):
        ax.text(v + 0.8, i, f"{v:.1f} s" if v >= 0.1 else "< 0.1 s", va="center", fontsize=8.5)
    ax.set_xlim(0, 72)
    ax.set_xlabel("Cold-start latency (seconds), rules backend")
    ax.grid(axis="x", alpha=0.3, color="#9bb0c8", lw=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def main():
    figs = {"r3_architecture.png": fig_architecture, "r3_router.png": fig_router, "r3_revenue.png": fig_revenue,
            "r3_sensitivity.png": fig_sensitivity, "r3_latency.png": fig_latency}
    for name, fn in figs.items():
        fn(REP / name)
    ev = evaluate()
    doc = Document()
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.3)
        s.top_margin = s.bottom_margin = Cm(2.2)

    from hotel_agent.report3_body import build
    build(doc, ev)

    out = REP / ("manuscript_journal.docx" if JOURNAL else "third_report.docx")
    for n in range(2, 20):
        try:
            doc.save(out)
            break
        except PermissionError:
            out = REP / (f"manuscript_journal_v{n}.docx" if JOURNAL else f"third_report_v{n}.docx")
    print(out)


if __name__ == "__main__":
    main()
