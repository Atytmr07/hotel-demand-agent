"""Journal-style manuscript (Elsevier preprint layout, no line numbers). Run: python -m hotel_agent.build_manuscript"""
import json
import os

os.environ["JOURNAL"] = "1"  # black text, grey tables (must be set before importing build_report)

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from hotel_agent.build_report import _border, _font, bullets, figure, head, para, table
from hotel_agent.eval_router import evaluate

REP = os.path.join(os.path.dirname(__file__), "..", "..", "reports")
REP = os.path.abspath(REP)
JOURNAL_NAME = "[Target journal]"


def page_number(par):
    r = par.add_run()
    for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if t:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), t)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = txt
        r._r.append(e)
    _font(r, 10)


def authors_line(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    for name, sup, last in (("Süeda Yurdakonar", "a", False), ("Emre Atay Tümer", "a,∗", True)):
        _font(p.add_run(name), 12)
        s = p.add_run(sup)
        _font(s, 12)
        s.font.superscript = True
        if not last:
            _font(p.add_run(", "), 12)


def main():
    ev = evaluate()
    ins_ok, ins_n = ev["in_sample"]
    ho_ok, ho_n = ev["held_out"]
    X = json.loads(open(os.path.join(REP, "experiments.json"), encoding="utf-8").read())
    ex = {e["hotel"]: e for e in X["experiments"]}
    R, C = ex["Resort Hotel"], ex["City Hotel"]
    be = X["break_even_walk_x"]
    sens = pd.read_csv(os.path.join(REP, "sensitivity.csv"))
    sens = sens[sens.capacity_q == 0.9]

    def rel(e, v):
        return 100 * (e["revenue"][v] / e["revenue"]["rule_show_rate"] - 1)

    doc = Document()
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.5)
        s.top_margin = s.bottom_margin = Cm(2.4)
        fp = s.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        page_number(fp)

    para(doc, "When Does Optimization Beat a Simple Rule? Forecasting and Overbooking on Real Hotel Booking Data, with a Tool-Calling Agent Interface",
         size=17, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    authors_line(doc)
    para(doc, "aDepartment of Industrial Engineering, Antalya Bilim University, Çıplaklı Mah. Farabi Cad. No: 23, Döşemealtı, Antalya, 07190, Türkiye",
         size=9.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    p_ = para(doc, "", size=4, space_after=4)
    _border(p_, "000000", 6)

    head(doc, "Abstract", 1)
    para(
        doc,
        "Hotels overbook because many guests cancel, and a mixed-integer program (MILP) is the textbook way to choose the booking limit. Whether it is worth its "
        "complexity over a one-line rule is rarely tested on real data. We forecast daily occupancy for two hotels from 119,390 real bookings (validation MAPE 2.3 to 3.6%) "
        "and compare a scenario-based MILP with a show-rate rule in a 112-day walk-forward backtest. Against no overbooking both policies raise revenue by 32 to 60%, but at the "
        f"assumed walk cost the rule earns more than the MILP: {R['milp_vs_rule_%']:.1f}% at the Resort hotel (95% block-bootstrap interval {R['ci95_%'][0]:.1f} to "
        f"{R['ci95_%'][1]:.1f}) and {C['milp_vs_rule_%']:.1f}% at the City hotel ({C['ci95_%'][0]:.1f} to {C['ci95_%'][1]:.1f}). The MILP overtakes the rule only when a walked guest "
        f"costs less than about {be['Resort Hotel']:.2f} (Resort) or {be['City Hotel']:.2f} (City) times the room price. Replacing the forecast with an uninformative constant changes the "
        f"MILP's revenue by {R['no_info_vs_model_%']:+.1f}% and {C['no_info_vs_model_%']:+.1f}%, and supplying the true demand does not help, so the forecast is not what limits revenue on these data. "
        "We also expose the analysis through a tool-calling agent with input validation and an audit log, and report its routing accuracy on seen and unseen questions. "
        "All code and results are public."
    )
    para(doc, "Keywords: overbooking; revenue management; demand forecasting; mixed-integer programming; hotel cancellations; tool-calling agents",
         size=10.5, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    p_ = para(doc, "", size=4, space_after=2)
    _border(p_, "000000", 6)
    para(doc, "∗Corresponding author. Email: emreatay.tumer@std.antalya.edu.tr (Emre Atay Tümer); Süeda Yurdakonar: [email to be added].",
         size=9, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)
    para(doc, f"Preprint submitted to {JOURNAL_NAME}, December 2026", size=9, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)

    # ---- 1 Introduction
    head(doc, "1. Introduction", 1)
    head(doc, "1.1 Overbooking under cancellations", 2)
    para(
        doc,
        "A hotel that accepts no more reservations than it has rooms loses revenue whenever a guest cancels or does not arrive. Overbooking, accepting more "
        "reservations than capacity, recovers part of that loss at the risk of walking guests, that is, relocating them at a cost. The problem has a long history in airline revenue "
        "management [1, 2, 3], and cancellation rates in hotels can be high: in the dataset we use, about 40% of bookings are cancelled [4]. The textbook response is an "
        "optimization model that chooses a booking limit from the distribution of demand, cancellations and show-ups [3]. The practical response is often a rule of thumb, "
        "for example dividing capacity by the historical show-up rate."
    )
    head(doc, "1.2 Forecasting and decision making", 2)
    para(
        doc,
        "Short-term occupancy can be forecast with classical time-series models [5] and with machine-learning regressors such as random forests [6] and gradient boosting [7]. "
        "Hotel-specific work has focused on predicting individual cancellations [8]. Less is known about how much forecast accuracy matters for the booking limit that follows from it. "
        "If limits are driven by the show-up distribution and costs rather than by expected demand, a better forecast may add little revenue, whatever its accuracy gain."
    )
    head(doc, "1.3 Tool-calling agents", 2)
    para(
        doc,
        "Language-model agents that call external tools [9, 10] make analyses reachable through questions rather than code, but numbers produced by a language model are not "
        "guaranteed to be correct. A conservative design keeps every figure inside deterministic tools and uses the model only to route questions. We build such an interface for our "
        "pipeline and evaluate it, as a secondary contribution."
    )
    head(doc, "1.4 Research questions and contributions", 2)
    para(doc, "Four research questions guide the study:")
    bullets(
        doc,
        [
            "RQ1. How accurately can daily hotel occupancy be forecast 28 days ahead, and does the best model depend on the hotel?",
            "RQ2. Does a scenario-based MILP earn more than a calibrated one-line rule, and how does the answer depend on the cost of walking a guest?",
            "RQ3. How much of the MILP's revenue depends on forecast quality?",
            "RQ4. Can the analysis be exposed through an agent that routes questions reliably, and at what cost and delay?",
        ],
    )
    para(
        doc,
        "Two hypotheses were formulated: H1, the MILP earns more than the rule at every walk cost, because it uses the full distribution; H2, a better forecast earns more revenue. "
        "H2 was written down before its experiment; for H1 the sensitivity grid had already been computed, so it is not a preregistered test. The contributions are an open, tested pipeline on a public "
        "dataset; a break-even walk cost for the MILP against a calibrated rule, with uncertainty; evidence that forecast accuracy matters little for the booking limit on these data; "
        "and a measured evaluation of an agent interface to the analysis."
    )

    # ---- 2 Methods
    head(doc, "2. Methods", 1)
    head(doc, "2.1 Data", 2)
    para(
        doc,
        "We use the Hotel booking demand dataset [4]: 119,390 bookings of a resort hotel and a city hotel in Portugal, July 2015 to August 2017. Bookings are turned into a "
        "daily series of occupied rooms by adding arrivals and subtracting departures. The first 14 days and the days after the last arrival are removed, because stays that "
        "start outside the data distort them, which leaves 779 days. Canceled bookings are excluded from the net series; the gross series, which includes them, is the demand "
        "to be forecast, and the daily ratio of net to gross is the show-up rate."
    )
    head(doc, "2.2 Forecasting", 2)
    para(
        doc,
        "Five models are compared at a direct 28-day horizon: seasonal naive, ARIMA(2,1,2), SARIMA(1,1,1)x(0,1,1,7), random forest and XGBoost with lagged features. "
        "Selection uses the mean absolute percentage error (MAPE) over four forward-chaining validation folds, and is made by code. In the backtest the model is selected "
        "on data before the evaluation window."
    )
    head(doc, "2.3 Optimization", 2)
    para(
        doc,
        "For each day a booking limit L is chosen as an integer decision variable. Scenarios (40 per day) combine a forecast-error draw from the validation errors and a show-up "
        "rate from history. In each scenario the accepted bookings are min(L, G), where G is the scenario's gross demand, the guests who arrive are those accepted times the show-up rate, "
        "and the hotel sells min(S, C) rooms and walks max(S − C, 0) guests, with S the arrivals and C the capacity. Profit is room price times rooms sold minus walk cost times walked guests. "
        "The min and max terms are linearized with binary variables, and the problem is solved per day with PuLP and CBC [11]. The formulation was checked against brute-force "
        "enumeration of every limit."
    )
    head(doc, "2.4 Baselines and assumptions", 2)
    para(
        doc,
        "Three policies serve as baselines: no overbooking (limit equals capacity); a fixed 10% overbooking rule; and a show-rate rule that sets the limit to capacity divided by the "
        "mean historical show-up rate. The dataset contains no capacity, so we set it to the 90th percentile of net daily occupancy (183 rooms at the Resort, 223 at the City hotel). "
        "The room price is the mean daily rate of stays (about 93 and 108 USD). The walk cost is a multiple of the room price, 1.5 by default and varied from 0.5 to 10. "
        "Demand is assumed to be observed independently of capacity."
    )
    head(doc, "2.5 Backtest and statistics", 2)
    para(
        doc,
        "The evaluation window is the last 112 days, split into four consecutive 28-day folds. In each fold, forecasts, error distributions and show-up rates use only earlier data. "
        "Realized revenue is computed from actual demand and show-up. To quantify uncertainty in the difference between the MILP and the rule, we resample the daily revenue difference "
        "in blocks of 7 days (2,000 draws) and report 95% percentile intervals. To measure the value of the forecast, we replace the MILP's forecast with (a) the training-mean "
        "constant, which carries no information about the test days, and (b) the realized demand (oracle), keeping scenarios and costs unchanged."
    )
    head(doc, "2.6 Agent interface", 2)
    para(
        doc,
        "Five read-only tools return all figures: a forecast, booking limits, a policy comparison, a sensitivity table and the assumptions. The default backend is a deterministic "
        "keyword router in Turkish and English with input validation (hotel, walk-cost range, horizon), refusal of out-of-scope questions and a JSONL audit log. An optional "
        "language-model backend through function calling falls back to the router on any error; it was not tested, because no API key was available. "
        f"The router was evaluated on {ins_n} questions written together with it and on {ho_n} questions written afterwards and not used for tuning; a miss is called safe if it ends in a refusal "
        "or a request for the hotel, and unsafe if it runs a wrong tool."
    )
    figure(doc, "r3_architecture.png", "Figure 1: Architecture of the agent interface. Every number in an answer comes from a tool.", width=15.5)

    # ---- 3 Results
    head(doc, "3. Results", 1)
    head(doc, "3.1 Forecast accuracy (RQ1)", 2)
    table(
        doc,
        ["Model", "Resort MAPE (%)", "City MAPE (%)"],
        [["Random forest", "2.29", "3.56"], ["XGBoost", "2.37", "3.32"], ["ARIMA(2,1,2)", "3.17", "3.48"],
         ["SARIMA(1,1,1)x(0,1,1,7)", "3.81", "3.99"], ["Seasonal naive", "4.68", "3.59"]],
        caption="Table 1: Validation error of the forecast models at a 28-day horizon.",
    )
    para(
        doc,
        "Errors are between 2 and 4% for every non-naive model. The best model differs by hotel: random forest at the Resort and XGBoost at the City hotel. At the City hotel the five models lie within "
        "0.7 points of each other, so the choice of model is not decisive there."
    )
    head(doc, "3.2 Revenue against the baselines (RQ2)", 2)
    figure(doc, "r3_revenue.png", "Figure 2: Realized revenue over the last 112 days relative to no overbooking (walk cost 1.5 × room price).", width=12.5)
    para(
        doc,
        "Both optimizing policies beat no overbooking by a wide margin, mainly because of the high cancellation rate; the fixed 10% rule gains only about 10%. "
        f"The show-rate rule earns more than the MILP: the MILP is {R['milp_vs_rule_%']:.1f}% below it at the Resort (95% interval {R['ci95_%'][0]:.1f} to {R['ci95_%'][1]:.1f}) and "
        f"{C['milp_vs_rule_%']:.1f}% below it at the City hotel ({C['ci95_%'][0]:.1f} to {C['ci95_%'][1]:.1f}). Both intervals exclude zero. In the Resort backtest no guest was walked under any "
        "policy, so the rule's advantage consists of extra accepted bookings, which means the MILP was too cautious. At the City hotel the MILP walked 5 guests and the rule 13."
    )
    head(doc, "3.3 Dependence on the walk cost (RQ2)", 2)
    rows = []
    for m, g in sens.groupby("walk_x_adr"):
        a = g[g.hotel == "Resort Hotel"].iloc[0]
        b = g[g.hotel == "City Hotel"].iloc[0]
        rows.append([f"{m:g}", f"{a['milp_vs_rule_%']:+.1f}", f"{b['milp_vs_rule_%']:+.1f}"])
    table(doc, ["Walk cost (× room price)", "Resort (%)", "City (%)"], rows,
          caption="Table 2: MILP revenue relative to the show-rate rule for different walk costs (capacity = 90th percentile).")
    figure(doc, "r3_sensitivity.png", "Figure 3: MILP revenue relative to the show-rate rule as a function of the assumed walk cost. Above zero the MILP is better.", width=12.5)
    para(
        doc,
        f"Interpolating the grid, the MILP breaks even with the rule at a walk cost of {be['Resort Hotel']:.2f} times the room price at the Resort and {be['City Hotel']:.2f} at the City hotel. "
        "Below this it earns up to 3.3% more; above it, it loses up to 14% at ten times the room price. H1 is therefore rejected. Whether the MILP is worth using depends "
        "on a single quantity, the real cost of walking a guest, which the dataset does not contain. A walked guest plausibly costs a comparable room elsewhere plus compensation, "
        "which would put the multiple at or above one, where the rule is at least as good; we have no source for this figure and treat it as an assumption."
    )
    head(doc, "3.4 Value of the forecast (RQ3)", 2)
    table(
        doc,
        ["MILP forecast input", "Resort (%)", "City (%)"],
        [
            ["Selected model", f"{rel(R, 'selected_model'):+.1f}", f"{rel(C, 'selected_model'):+.1f}"],
            ["No information (training mean)", f"{rel(R, 'no_information'):+.1f}", f"{rel(C, 'no_information'):+.1f}"],
            ["Oracle (realized demand)", f"{rel(R, 'oracle'):+.1f}", f"{rel(C, 'oracle'):+.1f}"],
        ],
        caption="Table 3: MILP revenue relative to the show-rate rule under three forecast inputs (walk cost 1.5 × room price).",
    )
    para(
        doc,
        f"Removing the forecast changes the MILP's revenue by {R['no_info_vs_model_%']:+.1f}% at the Resort and {C['no_info_vs_model_%']:+.1f}% at the City hotel; giving it the true demand changes it by "
        f"{R['oracle_vs_model_%']:+.1f}% and {C['oracle_vs_model_%']:+.1f}%. Better information does not help in either case. The decisions explain why: forecast demand is at or above the recommended limit on "
        f"{100 * R['forecast_ge_limit_share']:.0f}% (Resort) and {100 * C['forecast_ge_limit_share']:.0f}% (City) of backtest days, so the limit is set by the show-up distribution and the costs. "
        "H2 receives little support in this regime."
    )
    head(doc, "3.5 Agent interface (RQ4)", 2)
    figure(doc, "r3_router.png", "Figure 4: Routing accuracy of the rules backend on questions written with the router and on questions written afterwards.", width=12)
    para(
        doc,
        f"The router answered {ins_ok} of {ins_n} questions that were written together with it, but only {ho_ok} of {ho_n} ({100 * ho_ok / ho_n:.0f}%) of the new paraphrases written after it was "
        f"frozen. All {ho_n - ho_ok} misses were safe: the router ran no tool and asked for a rephrase. No wrong tool was run. The first call of a tool takes 12 to 61 s on a laptop "
        "(the policy comparison is the slowest) and later calls use caches. The rules backend has no per-query cost. The held-out set is small and written by the authors, so the "
        "67% has wide uncertainty."
    )

    # ---- 4 Discussion
    head(doc, "4. Discussion", 1)
    head(doc, "4.1 Optimization versus a calibrated rule", 2)
    para(
        doc,
        "The MILP did not beat a one-line rule at the default cost, and the rule's advantage was statistically distinguishable from zero in the backtest window. A likely reason is that the "
        "scenario model overstates the risk of walking guests: realized walks were rare even under the rule. A rule calibrated to the observed average show-up rate adapts to the realized "
        "level, while the MILP's scenarios inherit variability from the training period. This explanation was not tested; a simulation with a known show-up law would separate it "
        "from chance."
    )
    head(doc, "4.2 Why the forecast matters little", 2)
    para(
        doc,
        "With a cancellation rate of about 40% and a limit that is on the order of capacity divided by the show-up rate, forecast demand exceeds the limit on most days. "
        "The limit then depends on how many accepted bookings will show up, not on how many will be requested. A hotel that is not constrained on most days, or a forecast of "
        "cancellations rather than occupancy, could behave differently, and testing that is a natural next step."
    )
    head(doc, "4.3 Magnitude of the recommended limits", 2)
    para(
        doc,
        "The recommended limits are large: for the 28 days after the end of the data they are the same on every day (244 rooms at the Resort against a capacity of 183; about 350 at the "
        "City hotel against 223 at a walk cost of 3 times the room price). This follows from the high cancellation rate and the assumed capacity, and is not advice for a real hotel."
    )
    head(doc, "4.4 Limitations", 2)
    bullets(
        doc,
        [
            "Capacity and walk cost are assumptions, and the ranking of the MILP and the rule depends on the latter (Table 2). Demand is assumed independent of capacity.",
            "One dataset, two hotels, two years of data ending in 2017. The backtest has 112 days; the block bootstrap covers sampling noise inside that window, not differences between seasons.",
            "The MILP is compared with one rule. Other revenue-management baselines, for example newsvendor-style limits or EMSR-type heuristics [3], were not tested.",
            "The forecast target is occupancy; cancellations were not forecast directly.",
            "The language-model backend of the agent is untested, the routing evaluation uses 12 held-out questions written by the authors, and the latencies come from one laptop.",
        ],
    )

    # ---- 5 Conclusions
    head(doc, "5. Conclusions", 1)
    para(
        doc,
        "On real booking data, a scenario-based MILP did not earn more than a calibrated show-rate rule unless a walked guest costs less than about one room price, "
        "and forecast quality was not what limited its revenue. These are negative findings reported with uncertainty. Before submission we plan to replace the assumed capacity and walk cost "
        "with ranges drawn from the revenue-management literature and to report conclusions as regions of that parameter space; to add standard baselines and a stochastic simulation with a known "
        "show-up law; to forecast cancellations and re-test H2; to add a second public dataset and further backtest windows; and to evaluate the language-model backend of the agent on a "
        "larger, independently written question set."
    )

    head(doc, "CRediT authorship contribution statement", 1)
    para(doc, "[To be completed by the authors.]")
    head(doc, "Ethics statement", 1)
    para(doc, "This study used only a publicly available, anonymised hotel booking dataset released by its original authors [4]. No new data were collected from human participants.")
    head(doc, "Declaration of competing interest", 1)
    para(doc, "The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.")
    head(doc, "Funding", 1)
    para(doc, "This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.")
    head(doc, "Data availability", 1)
    para(doc, "The Hotel booking demand dataset is available from the original publication [4]. Code, tests, backtest and sensitivity results, and the experiment outputs are available at https://github.com/Atytmr07/hotel-demand-agent.")
    head(doc, "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process", 1)
    para(
        doc,
        "During the preparation of this work the authors used Claude (Anthropic) for language editing, structuring and coding assistance. After using this tool, the authors reviewed "
        "and edited the content as needed and take full responsibility for the content of the published article."
    )

    head(doc, "References", 1)
    refs = [
        "K. Rothstein, OR and the airline overbooking problem, Operations Research 33 (1985) 237–248.",
        "J. Subramanian, S. Stidham, C. J. Lautenbacher, Airline yield management with overbooking, cancellations, and no-shows, Transportation Science 33 (1999) 147–167.",
        "K. T. Talluri, G. J. van Ryzin, The Theory and Practice of Revenue Management, Springer, 2004.",
        "N. Antonio, A. De Almeida, L. Nunes, Hotel booking demand datasets, Data in Brief 22 (2019) 41–49. doi:10.1016/j.dib.2018.11.126.",
        "R. J. Hyndman, G. Athanasopoulos, Forecasting: Principles and Practice, OTexts, 3rd edition, 2021.",
        "L. Breiman, Random forests, Machine Learning 45 (2001) 5–32.",
        "T. Chen, C. Guestrin, XGBoost: A scalable tree boosting system, in: Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, 2016, pp. 785–794.",
        "N. Antonio, A. De Almeida, L. Nunes, Predicting hotel booking cancellation to decrease uncertainty and increase revenue, Tourism & Management Studies 13 (2017) 25–39.",
        "S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, Y. Cao, ReAct: Synergizing reasoning and acting in language models, in: International Conference on Learning Representations (ICLR), 2023.",
        "T. Schick, J. Dwivedi-Yu, R. Dessì, R. Raileanu, M. Lomeli, L. Zettlemoyer, N. Cancedda, T. Scialom, Toolformer: Language models can teach themselves to use tools, in: Advances in Neural Information Processing Systems (NeurIPS), 2023.",
        "S. Mitchell, M. O'Sullivan, I. Dunning, PuLP: A linear programming toolkit for Python, The University of Auckland, 2011.",
    ]
    for i, r_ in enumerate(refs, 1):
        para(doc, f"[{i}] {r_}", size=10, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=3)

    out = os.path.join(REP, "manuscript_journal_format.docx")
    for n in range(2, 20):
        try:
            doc.save(out)
            break
        except PermissionError:
            out = os.path.join(REP, f"manuscript_journal_format_v{n}.docx")
    print(out)


if __name__ == "__main__":
    main()
