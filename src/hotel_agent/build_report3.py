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
from hotel_agent.build_report import NAVY, SLATE, _border, bullets, figure, head, para, table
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
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 46)
    ax.axis("off")

    def box(x, y, w, h, text, fc, ec=NAVYHEX, size=9, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec=ec, lw=1.2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, fontweight="bold" if bold else "normal", color="#111111")

    def arrow(x1, y1, x2, y2, label=None):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, lw=1.3, color=NAVYHEX))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 1.6, label, ha="center", fontsize=7.5, color="#444444", style="italic")

    box(1, 17, 15, 12, "User question\n(Turkish or English)", "#DCEBF7", bold=True)
    box(22, 25, 20, 14, "Agent\nrules router (default)\nor Gemini function\ncalling (optional)", "#CFE9DD", bold=True)
    box(22, 6, 20, 12, "Guardrails\nscope check, input\nvalidation, hotel and\ncost ranges", "#FBE3CC")
    box(48, 12, 24, 22, "Tools (read-only)\nget_forecast\nrecommend_limits\ncompare_policies\nsensitivity_table\nexplain_assumptions", "#E4E7F5", bold=False)
    box(78, 26, 20, 14, "Models\nRandom Forest, XGBoost,\nARIMA, SARIMA\nMILP (PuLP / CBC)", "#F6EFC9")
    box(78, 6, 20, 12, "Data\nHotel booking demand\n119,390 bookings", "#F6EFC9")
    box(44, 0.5, 32, 7, "Audit log (JSONL): question, tools, args, time", "#EEEEEE", size=7.5)
    arrow(16.5, 23, 21.5, 31, "question")
    arrow(32, 24.6, 32, 18.6)
    arrow(42.5, 14, 47.5, 20)
    ax.text(35, 3.5, "validated call", fontsize=7.5, color="#444444", style="italic")
    arrow(42.5, 33, 47.5, 29)
    arrow(72.5, 28, 77.5, 31)
    arrow(72.5, 18, 77.5, 13)
    arrow(60, 11.5, 60, 8)
    ax.text(50, 43.5, "Hotel Revenue Copilot: every number in an answer comes from a tool", ha="center", fontsize=11, fontweight="bold", color=NAVYHEX)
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
    ins_ok, ins_n = ev["in_sample"]
    ho_ok, ho_n = ev["held_out"]

    doc = Document()
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.3)
        s.top_margin = s.bottom_margin = Cm(2.2)

    para(doc, "Hotel Revenue Copilot: A Tool-Calling Agent for Occupancy Forecasting and Overbooking Decisions on Real Booking Data",
         size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4, color=NAVY)
    para(doc, "Süeda Yurdakonar (230203006) and Emre Atay Tümer (240203054)", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
    p_ = para(doc, "IE 4023, 3rd Report, December 2026", size=10, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10, color=SLATE)
    _border(p_, "1F3864", 12)

    head(doc, "Abstract", 1)
    para(
        doc,
        "We extend our second-report pipeline for hotel demand forecasting and overbooking into an agent that answers questions in Turkish and English by "
        "calling five read-only tools: a forecast, a mixed-integer program (MILP) for daily booking limits, a backtest comparison of policies, a sensitivity "
        "table and an assumptions report. All numbers in an answer come from the tools. The agent runs without any language model through a deterministic "
        "router, and can optionally use Gemini function calling, falling back to the router on any error. Guardrails validate inputs, refuse out-of-scope "
        "questions, and every call is written to an audit log. On real booking data (119,390 bookings from two hotels) the system forecasts 28-day occupancy "
        "with a validation MAPE of 2.3 to 3.3% and, in a 112-day backtest, raises revenue over no overbooking by 32 to 58% with the MILP, although a simple "
        f"show-rate rule is 2 to 4% better at the assumed cost. The router answers {ins_ok} of {ins_n} of our own questions correctly but only {ho_ok} of {ho_n} "
        "new ones; all misses were safe refusals. The optional language-model path was not tested because no API key was available."
    )

    head(doc, "1. Introduction", 1)
    para(
        doc,
        "A revenue manager at a hotel wants answers to questions such as how full the hotel will be, how many bookings to accept, and how much a policy gains over "
        "a simple rule. Our second report built the forecasting and optimization parts as Python functions. This report turns them into an agent that a "
        "non-programmer can query, and asks a practical question: what does it take to make such an agent trustworthy enough to use? We answer with design "
        "choices (tool-only numbers, validation, a deterministic fallback, an audit trail) and with measurements (routing accuracy on seen and unseen questions, "
        "backtested revenue, sensitivity, and latency)."
    )
    para(
        doc,
        "Real-world scope: the data are real hotel bookings (Antonio et al., 2019 [1]) and the optimization is the overbooking problem that hotels solve. "
        "The system has not been deployed at a hotel, no user study was run, and capacity and walk cost are assumed. We state these limits in Section 6."
    )

    head(doc, "2. System design", 1)
    figure(doc, "r3_architecture.png", "Figure 1. Architecture of the Hotel Revenue Copilot. Dashed logic: the language-model backend is optional.", width=16)
    head(doc, "2.1 Tools", 2)
    table(
        doc,
        ["Tool", "What it returns", "Underlying method"],
        [
            ["get_forecast", "Mean and peak occupied rooms for the next 1-28 days; the selected model and its validation MAPE", "Seasonal-naive, ARIMA, SARIMA, Random Forest, XGBoost; 4-fold forward-chaining validation; lowest MAPE wins"],
            ["recommend_limits", "Daily booking limits for the next 28 days, with the assumptions used", "MILP per day (PuLP/CBC); demand and cancellation scenarios; verified against brute-force enumeration"],
            ["compare_policies", "Realized revenue of the MILP, a show-rate rule, a fixed 10% rule and no overbooking in the last 112 days", "Walk-forward backtest with no look-ahead"],
            ["sensitivity_table", "MILP revenue relative to the rule for walk costs from 0.5 to 10 x room price", "Precomputed grid"],
            ["explain_assumptions", "The modelling assumptions and limitations", "Static text"],
        ],
        caption="Table 1. The five tools. All are read-only.",
    )
    head(doc, "2.2 Agent backends and fallback", 2)
    para(
        doc,
        "The default backend is a rules router. It normalizes Turkish characters, detects the language, the hotel (Resort, City or both) and an optional walk-cost "
        "multiplier, and maps keywords to one of the tools in a fixed priority order. Questions that match nothing receive a message listing what the agent can do. "
        "Questions that match a tool but name no hotel receive a clarifying question. The optional backend sends the question to Gemini with the same five functions "
        "as tools and a system prompt that forbids invented figures. Any exception, such as a missing key, a network error or an empty answer, makes the agent fall "
        "back to the rules router, and the error is logged. The rules backend costs nothing to run."
    )
    head(doc, "2.3 Guardrails and audit", 2)
    bullets(
        doc,
        [
            "Input validation: the hotel must be Resort or City, the walk multiplier must lie in (0, 20], the horizon in 1-28 days. A violation returns an error message instead of a result (tested).",
            "Scope control: a question outside the five topics, including an attempt to override the instructions, runs no tool (tested).",
            "Read-only tools: the agent can only read data and compute; it cannot write files or call external services other than the optional model API.",
            "Scope notes: a question about a specific month receives a note that forecasts cover the 28 days after the last day in the data (31 August 2017).",
            "Audit trail: each call appends the question, backend, tools, arguments, duration and any error to logs/agent_calls.jsonl.",
        ],
    )

    head(doc, "3. Data and method", 1)
    para(
        doc,
        "We use the Hotel booking demand dataset [1]: 119,390 bookings for a resort hotel and a city hotel between July 2015 and August 2017. The data agent turns "
        "bookings into a daily series of occupied rooms, drops cancellations and trims the first 14 days and the days after the last arrival, which are distorted "
        "by stays that begin outside the data (779 days remain). The forecast agent compares five models by MAPE on a 28-day horizon. The optimization agent chooses, "
        "for each day, an integer booking limit that maximizes expected profit over 40 scenarios of forecast error and show-up rate, where the profit counts room "
        "revenue and subtracts a walk cost for each guest above capacity. The MILP was checked against brute-force enumeration of every limit."
    )
    para(
        doc,
        "Assumptions: the dataset contains no capacity, so we set it to the 90th percentile of net occupancy (183 rooms for the Resort and 223 for the City hotel). "
        "The walk cost defaults to 1.5 x the mean room price. Demand is assumed to be observed independently of capacity."
    )

    head(doc, "4. Results", 1)
    head(doc, "4.1 Forecast accuracy", 2)
    table(
        doc,
        ["Model (MAPE %, 28-day horizon)", "Resort", "City"],
        [["Random Forest", "2.29", "3.56"], ["XGBoost", "2.37", "3.32"], ["ARIMA(2,1,2)", "3.17", "3.48"],
         ["SARIMA(1,1,1)x(0,1,1,7)", "3.81", "3.99"], ["Seasonal naive", "4.68", "3.59"]],
        caption="Table 2. Validation error by model. No single model wins at both hotels, so the agent selects the model from the data.",
    )
    head(doc, "4.2 Revenue and sensitivity", 2)
    figure(doc, "r3_revenue.png", "Figure 2. Backtest over the last 112 days: realized revenue relative to accepting no overbooking (walk cost 1.5 x room price).", width=12.5)
    para(
        doc,
        "Every overbooking policy beats none, because about 40% of bookings in this dataset are cancelled. The MILP gains 32.4% (Resort) and 57.6% (City), "
        "but the simple show-rate rule, which sets the limit to capacity divided by the average show-up rate, gains 37.5% and 60.4%. The MILP walks fewer guests "
        "in the City hotel (5 against 13), which is the benefit it trades revenue for."
    )
    figure(doc, "r3_sensitivity.png", "Figure 3. How the MILP compares with the show-rate rule as the assumed walk cost changes. Above zero the MILP is better.", width=12.5)
    para(
        doc,
        "The MILP beats the rule only when the walk cost is about half the room price (+3.3% Resort, +2.6% City); at one room price it is about level (-1.1% Resort, -0.1% City), and at higher "
        "costs it loses up to 14%. The scenarios appear to overstate the risk of walking guests, since realized walks were rare even under the rule. The "
        "conclusion therefore depends on one assumption the data cannot supply."
    )
    para(
        doc,
        "A property of the recommendations is visible in the agent's own answers: for the 28 days after the data end, the recommended limit is the same on every day "
        "(244 rooms for the Resort and about 350 for the City hotel at a walk cost of 3 x). Forecast demand exceeds the limit on every one of those days, so the limit "
        "depends on the show-up distribution and the costs rather than on the forecast. The forecast matters only on days when demand is below the limit."
    )

    head(doc, "4.3 Does the agent understand questions?", 2)
    figure(doc, "r3_router.png", "Figure 4. Routing accuracy of the rules backend on questions written together with the router and on questions written afterwards.", width=12.5)
    para(
        doc,
        f"We wrote {ins_n} questions together with the router (Turkish and English, with missing-hotel and out-of-scope cases) and the router answered all of them "
        f"correctly. We then wrote {ho_n} new paraphrases and froze the router before testing: {ho_ok} were correct ({100 * ho_ok / ho_n:.0f}%). The {ho_n - ho_ok} misses "
        "were paraphrases the keyword lists did not contain (for example 'how many rooms will be occupied next month' or 'what changes if the relocation cost doubles'), "
        "and in every case the router refused to run a tool and asked the user to rephrase. No wrong tool was run. The in-sample figure is therefore not a fair estimate "
        f"of real use; the held-out {100 * ho_ok / ho_n:.0f}% is. A language-model backend would probably handle paraphrases better, which is why we built it, "
        "but we could not test it."
    )

    head(doc, "4.4 Latency and cost", 2)
    figure(doc, "r3_latency.png", "Figure 5. Cold-start latency of each tool on the authors' laptop (first call in a fresh process). Later calls reuse cached models and data.", width=12.5)
    para(
        doc,
        "The slowest first call is the policy comparison (about one minute) because it prepares four forecast folds; the sensitivity table and the assumptions are "
        "instant because they are precomputed or static. The rules backend has no per-query cost. For the optional model backend we estimate, from the mid-tier prices "
        "in our second report, about 0.014 USD per question with 3,000 input and 800 output tokens, or about 14 USD per 1,000 questions; this is an estimate, not a measurement."
    )

    head(doc, "5. Discussion", 1)
    bullets(
        doc,
        [
            "Keeping numbers inside tools is the main reliability choice. In the rules backend a wrong number is impossible by construction; in the model backend it is discouraged by the prompt and the tool interface but not enforced, and we did not test it.",
            "Falling back to a deterministic path made the agent usable at zero cost and robust to outages. The price is lower language coverage (67% on unseen questions).",
            "The optimization result is a decision-support finding rather than a recommendation to overbook by 60%: it rests on an assumed capacity, an assumed walk cost and a cancellation rate that is high for this dataset.",
            "Validation and refusals are cheap to build and test; they caught every unsafe case in our held-out set. Their value would show most in a deployed system with real users, which we did not have.",
        ],
    )

    head(doc, "6. Limitations", 1)
    bullets(
        doc,
        [
            "No deployment and no user study. The data are real but historical, from two hotels in one country, and end in August 2017.",
            "Capacity, walk cost and the independence of demand from capacity are assumptions; the conclusion about the MILP depends on them.",
            "The language-model backend is untested because no API key was available. Its tool-calling, its adherence to the no-invented-numbers rule and its handling of injected instructions are unverified.",
            "The held-out question set has only 12 questions written by the authors, so the 67% has wide uncertainty.",
            "Latency figures come from one laptop and a cold start.",
        ],
    )

    head(doc, "7. Conclusion", 1)
    para(
        doc,
        "We turned a forecasting and optimization pipeline into a tool-calling agent with validation, refusals, an audit log and a deterministic fallback, and measured "
        "it: forecast errors of 2 to 4%, a MILP that gains 32 to 58% over no overbooking but is not better than a simple rule at the assumed cost, a router that is "
        f"perfect on its own questions and {100 * ho_ok / ho_n:.0f}% accurate on unseen ones with no unsafe error, and one-minute worst-case latency. The next steps are to test "
        "the model backend with an API key, to enlarge and independently write the question set, to find a defensible walk cost from hotel practice, and to test the agent with a "
        "real revenue manager."
    )

    head(doc, "References", 1)
    for r_ in [
        "[1] Antonio, N., De Almeida, A., Nunes, L. (2019). Hotel booking demand datasets. Data in Brief, 22, 41-49. https://doi.org/10.1016/j.dib.2018.11.126",
        "[2] Project code, tests and evaluation scripts. https://github.com/Atytmr07/hotel-demand-agent",
        "[3] Comparison of eight AI agents and mid-tier price assumptions: our 2nd report (reports/AI_agents_comparison_article_v2.docx).",
    ]:
        para(doc, r_, size=10, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)

    out = REP / "third_report.docx"
    for n in range(2, 20):
        try:
            doc.save(out)
            break
        except PermissionError:
            out = REP / f"third_report_v{n}.docx"
    print(out)


if __name__ == "__main__":
    main()
