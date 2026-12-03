"""Body text of the 3rd report (research-article form)."""
import json
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH

from hotel_agent.build_report import JOURNAL, NAVY, SLATE, _border, bullets, figure, head, para, table

REP = Path(__file__).resolve().parents[2] / "reports"


def build(doc, ev):
    ins_ok, ins_n = ev["in_sample"]
    ho_ok, ho_n = ev["held_out"]
    X = json.loads((REP / "experiments.json").read_text())
    ex = {e["hotel"]: e for e in X["experiments"]}
    R, C = ex["Resort Hotel"], ex["City Hotel"]
    be = X["break_even_walk_x"]

    def rel(e, v):
        return 100 * (e["revenue"][v] / e["revenue"]["rule_show_rate"] - 1)

    para(doc, "When Does Optimization Beat a Simple Rule? Forecasting and Overbooking on Real Hotel Booking Data, with a Tool-Calling Agent Interface",
         size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4, color=NAVY)
    para(doc, "Süeda Yurdakonar (230203006) and Emre Atay Tümer (240203054)", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
    p_ = para(doc, "Manuscript draft, December 2026" if JOURNAL else "IE 4023, 3rd Report, December 2026. Working paper.", size=10, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10, color=SLATE)
    _border(p_, "1F3864", 12)

    head(doc, "Abstract", 1)
    para(
        doc,
        "Hotels overbook because many guests cancel, and a mixed-integer program (MILP) is the textbook way to choose the booking limit. We ask when it is worth the "
        "complexity. Using 119,390 real bookings from two hotels, we forecast daily occupancy (validation MAPE 2.3 to 3.6%) and compare a scenario-based MILP with a "
        f"one-line show-rate rule in a 112-day walk-forward backtest. Against no overbooking both gain 32 to 60% in revenue, but the rule is better than the MILP at the "
        f"assumed walk cost: {R['milp_vs_rule_%']:.1f}% at the Resort hotel (95% block-bootstrap interval {R['ci95_%'][0]:.1f} to {R['ci95_%'][1]:.1f}) and "
        f"{C['milp_vs_rule_%']:.1f}% at the City hotel ({C['ci95_%'][0]:.1f} to {C['ci95_%'][1]:.1f}). The MILP overtakes the rule only when a walked guest costs less than about "
        f"{be['Resort Hotel']:.2f} (Resort) or {be['City Hotel']:.2f} (City) times the room price. Replacing the forecast by an uninformative constant changes MILP revenue by "
        f"{R['no_info_vs_model_%']:+.1f}% and {C['no_info_vs_model_%']:+.1f}%, and giving it the true demand does not help, so in this data the forecast is not the "
        "bottleneck; the show-up distribution is. We also wrap the pipeline in a tool-calling agent with validation and an audit log, and report its routing accuracy "
        f"honestly ({ins_ok}/{ins_n} on questions we wrote with it, {ho_ok}/{ho_n} on unseen ones, no unsafe error)."
    )

    if JOURNAL:
        para(doc, "Keywords: overbooking; revenue management; demand forecasting; mixed-integer programming; hotel cancellations; tool-calling agents", size=10.5, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    head(doc, "1. Introduction", 1)
    para(
        doc,
        "Overbooking is one of the oldest applications of operations research in hospitality: accept more reservations than rooms, because some guests will not come. "
        "The academic answer is an optimization model; the practical answer is often a rule of thumb. We built the full pipeline (data, forecasting, optimization, backtest) and use it "
        "to answer research questions that are not settled by building the pipeline alone."
    )
    bullets(
        doc,
        [
            "RQ1. How accurately can daily hotel occupancy be forecast 28 days ahead, and does the best model depend on the hotel?",
            "RQ2. Does a scenario-based MILP earn more than a calibrated one-line rule, and how does the answer depend on the cost of walking a guest?",
            "RQ3. How much of the MILP's value comes from forecast quality?",
            "RQ4. Can the analysis be exposed through a tool-calling agent that is reliable enough to trust, and what does it cost?",
        ],
    )
    para(
        doc,
        "Hypotheses (H2 was written down before its experiment; for H1 the sensitivity grid had already been computed, so it is not a preregistered test): H1, the MILP earns more than the rule at every walk cost, because it uses the full "
        "distribution; H2, a better forecast earns more revenue. The data reject H1 at moderate and high walk costs, and give little support to H2 (Section 4). "
        "Contributions: (i) an end-to-end, tested, open pipeline on a public dataset; (ii) a break-even walk cost for the MILP against a calibrated rule, with uncertainty; "
        "(iii) evidence that forecast accuracy matters little for the booking limit on this data; (iv) a measured evaluation of an agent interface."
    )

    head(doc, "2. Data and methods", 1)
    para(
        doc,
        "Data. We use the Hotel booking demand dataset (Antonio, De Almeida and Nunes, 2019 [1]): 119,390 bookings of a resort hotel and a city hotel in Portugal, "
        "July 2015 to August 2017. Bookings are turned into a daily series of occupied rooms. The first 14 days and the days after the last arrival are dropped, "
        "because stays that start outside the data distort them (779 days remain). Roughly 40% of bookings are cancelled, which drives every result below."
    )
    para(
        doc,
        "Forecasting (RQ1). Five models are compared by MAPE with four forward-chaining folds and a 28-day direct horizon: seasonal naive, ARIMA(2,1,2), "
        "SARIMA(1,1,1)x(0,1,1,7), Random Forest and XGBoost with lagged features. The model with the lowest validation MAPE is selected by code, and, in the backtest, on data "
        "before the evaluation window."
    )
    para(
        doc,
        "Optimization (RQ2, RQ3). For each day an integer booking limit is chosen to maximize expected profit over 40 scenarios of forecast error and show-up rate; "
        "profit is room revenue minus a walk cost for each guest above capacity. The model was verified against brute-force enumeration. The comparison policy, the "
        "show-rate rule, sets the limit to capacity divided by the mean historical show-up rate. Both policies see only data before each fold."
    )
    para(
        doc,
        "Assumptions that the data cannot supply: capacity is the 90th percentile of net daily occupancy (183 rooms Resort, 223 City); room price is the mean daily rate "
        "(about 93 USD Resort and 108 USD City); the walk cost is a multiple of the room price (default 1.5; varied 0.5 to 10); demand is observed independently of capacity. "
        "Evaluation. Realized revenue over the last 112 days (four folds of 28 days), against no overbooking and against the rule. Uncertainty for the MILP-versus-rule "
        "difference comes from a 7-day block bootstrap (2,000 draws) of daily revenue differences."
    )

    head(doc, "3. Forecasting results (RQ1)", 1)
    table(
        doc,
        ["Model (validation MAPE %, 28-day horizon)", "Resort", "City"],
        [["Random Forest", "2.29", "3.56"], ["XGBoost", "2.37", "3.32"], ["ARIMA(2,1,2)", "3.17", "3.48"],
         ["SARIMA(1,1,1)x(0,1,1,7)", "3.81", "3.99"], ["Seasonal naive", "4.68", "3.59"]],
        caption="Table 1. Forecast error by model. The best model differs by hotel (Random Forest at the Resort, XGBoost at the City hotel), but the City spread among models is under 1 point.",
    )
    para(
        doc,
        "Errors of 2 to 4% are small. At the City hotel the five models are within about 0.7 points of each other, which already suggests that the choice of model "
        "will matter little for the decision; Section 4.3 tests this directly."
    )

    head(doc, "4. Optimization results (RQ2, RQ3)", 1)
    head(doc, "4.1 Revenue against the baselines", 2)
    figure(doc, "r3_revenue.png", "Figure 1. Backtest over the last 112 days: realized revenue relative to accepting no overbooking (walk cost 1.5 x room price).", width=12.5)
    para(
        doc,
        "Both policies beat no overbooking by a wide margin (+32 to +60%), mainly because of the 40% cancellation rate. The fixed 10% rule gains only about 10%. "
        f"The show-rate rule beats the MILP: {R['milp_vs_rule_%']:.1f}% (95% interval {R['ci95_%'][0]:.1f} to {R['ci95_%'][1]:.1f}) at the Resort and "
        f"{C['milp_vs_rule_%']:.1f}% ({C['ci95_%'][0]:.1f} to {C['ci95_%'][1]:.1f}) at the City hotel. Both intervals exclude zero, so the difference is not noise "
        "within this window. In the Resort backtest no guest was walked under any policy, so the rule's advantage is pure extra accepted bookings: the MILP is too "
        "cautious. At the City hotel the MILP walked 5 guests and the rule 13, so the MILP buys lower walk counts with revenue."
    )
    head(doc, "4.2 Dependence on the walk cost", 2)
    figure(doc, "r3_sensitivity.png", "Figure 2. MILP revenue relative to the show-rate rule as the assumed walk cost changes (capacity = 90th percentile). Above zero the MILP is better.", width=12.5)
    para(
        doc,
        f"Interpolating the grid, the MILP breaks even with the rule at a walk cost of {be['Resort Hotel']:.2f} (Resort) and {be['City Hotel']:.2f} (City) times the room "
        "price. Below that it earns up to 3.3% more; above it, it loses up to 14% at ten times the room price. H1 is therefore rejected. Whether the MILP is "
        "worth using depends on a single number, the true cost of walking a guest, that this dataset does not contain. A walked guest plausibly costs a comparable room elsewhere "
        "plus compensation, which would put the multiple at or above one, a range where the rule is at least as good; we have no source for this figure and flag it as an assumption."
    )
    head(doc, "4.3 How much does the forecast matter?", 2)
    table(
        doc,
        ["MILP input (revenue relative to the rule, %)", "Resort", "City"],
        [
            ["Selected forecast model", f"{rel(R, 'selected_model'):+.1f}", f"{rel(C, 'selected_model'):+.1f}"],
            ["No information (training-mean constant)", f"{rel(R, 'no_information'):+.1f}", f"{rel(C, 'no_information'):+.1f}"],
            ["Oracle (true demand)", f"{rel(R, 'oracle'):+.1f}", f"{rel(C, 'oracle'):+.1f}"],
        ],
        caption="Table 2. Revenue of the MILP under three forecast inputs, relative to the show-rate rule. Walk cost 1.5 x room price; same scenarios of show-up and error.",
    )
    para(
        doc,
        f"Removing the forecast changes revenue by {R['no_info_vs_model_%']:+.1f}% (Resort) and {C['no_info_vs_model_%']:+.1f}% (City); handing the MILP the true "
        f"demand changes it by {R['oracle_vs_model_%']:+.1f}% and {C['oracle_vs_model_%']:+.1f}%. In neither case does better information help. The reason is visible in "
        f"the decisions: forecast demand is at or above the recommended limit on {100 * R['forecast_ge_limit_share']:.0f}% (Resort) and {100 * C['forecast_ge_limit_share']:.0f}% "
        "(City) of backtest days, so the limit is set by the show-up distribution and the costs, not by demand. H2 receives little support: in an overbooked, "
        "high-cancellation regime a 2 to 4% occupancy forecast is not what drives revenue. This could change for a hotel that is not constrained most days, or with a "
        "forecast of cancellations rather than occupancy, which is the natural next experiment."
    )
    para(
        doc,
        "Caveat on magnitudes. The recommended limits themselves are large: for the 28 days after the end of the data they are the same on every day (244 rooms at the "
        "Resort against capacity 183; about 350 at the City hotel against 223 when the walk cost is 3 x). This follows from a 40% cancellation rate and an assumed "
        "capacity, and should not be read as advice for a real hotel."
    )

    head(doc, "5. Agent interface (RQ4)", 1)
    para(
        doc,
        "To make the analysis reachable without code, we wrapped it in a tool-calling agent (Figure 3). Five read-only tools (forecast, booking limits, policy comparison, "
        "sensitivity table, assumptions) return all numbers. The default backend is a deterministic keyword router in Turkish and English, with input validation "
        "(hotel, walk-cost range, horizon), refusal of out-of-scope questions and a JSONL audit log. An optional Gemini function-calling backend falls back to the "
        "router on any error; it is untested, because no API key was available, so we do not claim anything about it."
    )
    figure(doc, "r3_architecture.png", "Figure 3. Architecture of the agent interface. Every number in an answer comes from a tool.", width=15.5)
    figure(doc, "r3_router.png", "Figure 4. Routing accuracy of the rules backend on questions written together with the router and on questions written afterwards.", width=12)
    para(
        doc,
        f"Evaluation. The router answered {ins_ok} of {ins_n} questions we wrote together with it, but only {ho_ok} of {ho_n} ({100 * ho_ok / ho_n:.0f}%) new paraphrases "
        "written after it was frozen. All four misses were safe: the router refused to run a tool and asked for a rephrase; no wrong tool was run. The first call of a tool "
        "takes 12 to 61 seconds (the policy comparison is the slowest), later calls use caches, and the rules backend has no per-query cost. For a model backend we "
        "estimate about 14 USD per 1,000 questions from public mid-tier list prices (3,000 input and 800 output tokens per question); this is an estimate, not a measurement. The held-out set is small and written "
        "by the authors, so the 67% has wide uncertainty."
    )

    head(doc, "6. Limitations", 1)
    bullets(
        doc,
        [
            "Capacity and walk cost are assumptions, and the MILP-versus-rule ranking depends on the latter (Section 4.2). Our scenario model may overstate the risk of walking guests: realized walks were rare even under the rule.",
            "One dataset, two hotels, two years, ending in 2017. The backtest window is 112 days; the bootstrap covers sampling noise within it, not differences between seasons.",
            "The MILP is compared with one rule. Standard revenue-management baselines (for example newsvendor-style or EMSR-type limits) are not tested.",
            "Forecasting target is occupancy; cancellations are not forecast directly.",
            "The language-model backend of the agent is untested, and the routing evaluation uses 12 held-out questions written by the authors.",
        ],
    )

    head(doc, "7. Conclusion and path to a paper", 1)
    para(
        doc,
        "On real data, a scenario MILP did not beat a calibrated one-line rule unless a walked guest is cheaper than about one room night, and the forecast, the "
        "part we spent most effort on, was not what drove revenue. These are negative findings with uncertainty attached, which is where a short paper should start. "
        "To turn this work into a submission we would: (1) replace the assumed capacity and walk cost with ranges taken from the revenue-management literature and "
        "report conclusions as regions of that parameter space; (2) add the standard baselines and a stochastic simulation in which the true show-up law is known, "
        "so that the MILP's scenario error can be separated from the rule's luck; (3) forecast cancellations, not only occupancy, and test H2 again; (4) add a "
        "second public dataset and more backtest windows; (5) keep the agent as a reproducibility artifact, with the language-model backend evaluated on a larger, "
        "independently written question set."
    )

    head(doc, "References", 1)
    for r_ in [
        "[1] Antonio, N., De Almeida, A., Nunes, L. (2019). Hotel booking demand datasets. Data in Brief, 22, 41-49. https://doi.org/10.1016/j.dib.2018.11.126",
        "[2] Code, tests and experiments: https://github.com/Atytmr07/hotel-demand-agent (src/hotel_agent/experiments.py, eval_router.py).",
    ]:
        para(doc, r_, size=10, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)
