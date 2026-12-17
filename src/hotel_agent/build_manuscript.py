"""Journal-style manuscript (Elsevier preprint layout, no line numbers). Run: python -m hotel_agent.build_manuscript"""
import json
import os

COURSE = bool(os.environ.get("COURSE_REPORT"))  # COURSE_REPORT=1: same text with the course report styling
if not COURSE:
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


def load():
    J = lambda n: json.loads(open(os.path.join(REP, n), encoding="utf-8").read())
    X = J("experiments.json")
    d = {
        "ex": {e["hotel"]: e for e in X["experiments"]}, "be": X["break_even_walk_x"],
        "sens": pd.read_csv(os.path.join(REP, "sensitivity.csv")),
        "sim": pd.read_csv(os.path.join(REP, "sim_results.csv")),
        "roll": pd.read_csv(os.path.join(REP, "rolling_origin.csv")),
        "h2": {o["hotel"]: o for o in J("h2_cancellation.json")},
        "router": J("router_eval.json"), "safety": J("safety_eval.json"), "ev": evaluate(),
    }
    d["sens"] = d["sens"][d["sens"].capacity_q == 0.9]
    lat = os.path.join(REP, "latency.json")
    d["lat"] = J("latency.json") if os.path.exists(lat) else None
    return d


def main():
    D = load()
    ev, ex, be, sim, roll, h2, rt, sf = D["ev"], D["ex"], D["be"], D["sim"], D["roll"], D["h2"], D["router"], D["safety"]
    R, C = ex["Resort Hotel"], ex["City Hotel"]
    ins_ok, ins_n = ev["in_sample"]
    ho_ok, ho_n = ev["held_out"]

    def rel(e, v):
        return 100 * (e["revenue"][v] / e["revenue"]["rule_show_rate"] - 1)

    def rl(h, w, sub="all"):
        return roll[(roll.hotel == h) & (roll.walk_x == w) & (roll.subset == sub)].iloc[0]

    ms = sim[sim.policy == "milp"]
    rs = sim[sim.policy == "show_rate_rule"]
    sim_milp_regret_max = ms.regret_pct.max()
    sim_rule_regret_max = rs.regret_pct.max()
    low = ms[ms.walk_x <= 1.5].vs_rule_pct
    top = ms[ms.walk_x == 10].vs_rule_pct
    rr, rc = rl("Resort Hotel", 1.5), rl("City Hotel", 1.5)
    wr = roll[(roll.subset == "windows")]
    t = lambda h, k, kk: h2[h]["table"][f"{k}|{kk}"]["vs_baseline_%"]
    cr = lambda h, k: h2[h]["rules"][k]["vs_baseline_%"]

    doc = Document()
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.5)
        s.top_margin = s.bottom_margin = Cm(2.4)
        fp = s.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        page_number(fp)

    para(doc, "When Does Optimization Beat a Simple Rule? Forecasting, Show-Up Information and Overbooking on Real Hotel Booking Data",
         size=17, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    authors_line(doc)
    para(doc, "aDepartment of Industrial Engineering, Antalya Bilim University, Çıplaklı Mah. Farabi Cad. No: 23, Döşemealtı, Antalya, 07190, Türkiye",
         size=9.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    p_ = para(doc, "", size=4, space_after=4)
    _border(p_, "000000", 6)

    head(doc, "Abstract", 1)
    para(
        doc,
        "Hotels overbook because many guests cancel, and a mixed-integer program (MILP) is the textbook way to choose the booking limit. Whether it is worth its complexity over a one-line rule "
        "is rarely tested on real data. Using 119,390 real bookings from two hotels, we forecast daily demand (validation MAPE 2.3 to 3.6%) and compare a scenario-based MILP with a rule that divides "
        f"capacity by the historical show-up rate, in a 112-day backtest and in 12 rolling 28-day windows (336 days). At an assumed walk cost of 1.5 room prices the rule earns more: the MILP is "
        f"{rr['milp_vs_rule_pct']:.1f}% (Resort, 95% interval {rr['ci_lo']:.1f} to {rr['ci_hi']:.1f}) and {rc['milp_vs_rule_pct']:.1f}% (City, {rc['ci_lo']:.1f} to {rc['ci_hi']:.1f}) relative to it, and it wins only "
        f"below a walk cost of about {be['Resort Hotel']:.1f} room price. A simulation with a known show-up law shows that the formulation is not the cause: the MILP stays within "
        f"{sim_milp_regret_max:.2f}% of the best possible limit and is never more than {-low.min():.2f}% below the rule. On the real data the show-up rate drifts, and giving the optimizer a forecast of it raises "
        f"revenue by {t('Resort Hotel', 'model_forecast', 'forecast'):.0f}% (Resort) and {t('City Hotel', 'model_forecast', 'forecast'):.0f}% (City), whereas knowing true demand adds nothing; with equally current show-up information the MILP is ahead of the rule. "
        f"We also expose the analysis through a read-only tool-calling agent, whose router answered {rt['correct']['k']} of {rt['n']} questions correctly with no unsafe routing error. "
        "Code and data are public."
    )
    para(doc, "Keywords: overbooking; revenue management; demand forecasting; cancellations; mixed-integer programming; tool-calling agents",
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
        "A hotel that accepts no more reservations than it has rooms loses revenue whenever a guest cancels or does not arrive. Overbooking, accepting more reservations than capacity, recovers part "
        "of that loss at the risk of walking guests, that is, relocating them at a cost. The problem has a long history in airline revenue management [1, 2, 3, 4, 12], and it has been studied for hotels "
        "with optimization models [5, 6] and with choice behaviour and cancellations [7]. In the dataset used here about 40% of bookings are cancelled [13]. The textbook response is a model that "
        "chooses a booking limit from the distribution of demand and show-ups. The practical response is often a rule of thumb, for example dividing capacity by the historical show-up rate."
    )
    head(doc, "1.2 Forecasting and decision making", 2)
    para(
        doc,
        "Hotel demand can be forecast with classical time-series methods [8, 14] and with machine-learning regressors such as random forests [15] and gradient boosting [16], and a large part of the "
        "hotel literature predicts individual cancellations [9, 10, 11]. Less is known about how much each kind of information matters for the booking limit that follows. If the limit is driven by the "
        "show-up distribution and the costs, a better demand forecast may add little revenue whatever its accuracy gain, while information about show-ups may add a lot. We did not perform a "
        "systematic literature review; the sources cited here were chosen to position the study and were checked against Crossref."
    )
    head(doc, "1.3 Tool-calling agents", 2)
    para(
        doc,
        "Language-model agents that call external tools [17, 18] make analyses reachable through questions rather than code, but numbers produced by a language model are not guaranteed to be "
        "correct. A conservative design keeps every figure inside deterministic, validated tools and uses the model only to route questions. We build such an interface and evaluate it as a secondary contribution."
    )
    head(doc, "1.4 Research questions, hypotheses and contributions", 2)
    para(doc, "Five research questions guide the study:")
    bullets(
        doc,
        [
            "RQ1. How accurately can daily hotel occupancy be forecast 28 days ahead?",
            "RQ2. Does a scenario-based MILP earn more than a calibrated one-line rule, and how does the answer depend on the cost of walking a guest?",
            "RQ3. If the MILP loses, is the formulation at fault or the information it is given? (simulation with a known show-up law)",
            "RQ4. How much of the revenue depends on demand information, and how much on show-up information?",
            "RQ5. Can the analysis be exposed through an agent that routes questions reliably and safely, and at what delay?",
        ],
    )
    para(
        doc,
        "H1 (the MILP earns more than the rule at every walk cost) was not preregistered: the sensitivity grid already existed. The later experiments were preregistered in files written before the code was run "
        "(Section 2.6): S1 and S2 for the simulation, C1 to C3 for the show-up information, R1 and R2 for the rolling-origin evaluation. The contributions are an open, tested pipeline on a public dataset; "
        "a break-even walk cost for the MILP against a calibrated rule, with uncertainty; a simulation that separates formulation from information; evidence that show-up information, not demand information, "
        "limits revenue on these data; and a measured evaluation of an agent interface."
    )

    # ---- 2 Methods
    head(doc, "2. Methods", 1)
    head(doc, "2.1 Data", 2)
    para(
        doc,
        "We use the Hotel booking demand dataset [13]: 119,390 bookings of a resort hotel and a city hotel in Portugal, July 2015 to August 2017. Bookings are turned into a daily series of occupied "
        "rooms by adding arrivals and subtracting departures. The first 14 days and the days after the last arrival are removed, because stays that start outside the data distort them, which leaves 779 days. "
        "Cancelled bookings are excluded from the net series; the gross series, which includes them, is the demand to be forecast, and the daily ratio of net to gross is the show-up rate."
    )
    head(doc, "2.2 Forecasting", 2)
    para(
        doc,
        "Five models are compared at a direct 28-day horizon: seasonal naive, ARIMA(2,1,2), SARIMA(1,1,1)x(0,1,1,7), random forest and XGBoost with lagged features. Selection uses the mean absolute "
        "percentage error (MAPE) over four forward-chaining validation folds and is made by code. In every backtest the model is selected on data before the evaluation window."
    )
    head(doc, "2.3 Optimization and baselines", 2)
    para(
        doc,
        "For each day an integer booking limit L is chosen. Scenarios (40 per day) combine a forecast-error draw from validation errors with a show-up rate drawn from history. In each scenario the "
        "accepted bookings are min(L, G), with G the scenario's gross demand; the guests who arrive are those accepted times the show-up rate; the hotel sells min(S, C) rooms and walks max(S − C, 0) guests, "
        "with S the arrivals and C the capacity. Profit is room price times rooms sold minus walk cost times walked guests. The min and max terms are linearized with binary variables and solved per day with "
        "PuLP and CBC [19]. Because the only integer decision is L in [0, 2C], enumerating L gives the same optimum; the experiments use this exact enumeration for speed, and a test confirms it matches the "
        "MILP objective. Baselines are: no overbooking; a fixed 10% rule; the show-rate rule (limit = capacity divided by the mean historical show-up rate); and a binomial critical-ratio limit, which accepts "
        "bookings while the probability that arrivals reach capacity is at most price/(price + walk cost). We derived the latter from the marginal revenue of one more booking and checked it by enumeration; it "
        "assumes independent show-ups and unlimited demand. Because there is a single fare class, EMSR-type heuristics reduce to this rule and are not run separately."
    )
    head(doc, "2.4 Assumptions", 2)
    para(
        doc,
        "The dataset contains no capacity, so we set it to the 90th percentile of net daily occupancy (183 rooms at the Resort, 223 at the City hotel). The room price is the mean daily rate of stays "
        "(about 93 and 108 USD). The walk cost is a multiple of the room price, 1.5 by default and varied from 0.5 to 10 because we found no data source for it. Demand is assumed to be observed independently of capacity."
    )
    head(doc, "2.5 Evaluation", 2)
    para(
        doc,
        "The first backtest uses the last 112 days (four 28-day folds). The rolling-origin evaluation uses 12 consecutive 28-day windows (336 days) with the forecast model chosen once before the first window. "
        "Realized revenue is computed from actual demand and show-up. Uncertainty in the MILP-minus-rule difference is quantified by resampling the daily difference in blocks of 7 days (2,000 draws). "
        "To measure the value of demand information, the MILP's forecast is replaced by an uninformative constant (training mean) or by realized demand (oracle). To measure the value of show-up information, "
        "the optimizer's show-up input is varied over three levels, pooled history (the current system), a forecast of the daily show-up rate from the best of the five models, and the realized show-up rate, "
        "crossed with demand information at two levels, giving a 2 × 3 design; the rule is given the same three levels as its mean show-up rate."
    )
    head(doc, "2.6 Simulation and preregistration", 2)
    para(
        doc,
        "In the simulation, daily demand is negative binomial with mean equal to the smoothed real demand series and a dispersion fitted to the real residuals; every accepted booking shows up independently with probability p in {0.5, 0.6, 0.7, 0.8}. "
        "Policies see only 365 simulated history days. For each hotel, p, walk cost multiple in {0.5, 1, 1.5, 3, 5, 10} we run 200 repetitions over the 112 test days, with common random numbers across policies, and compare with the "
        "oracle limit that knows the true law (computed by exact summation). Hypotheses were fixed beforehand in reports/prereg_sim.md (S1: the MILP's regret is within 2 percentage points of the rule's at walk cost 1.5 or more; "
        "S2: the MILP is not more than 1 point below the rule at walk cost 1.5 for p = 0.6 and 0.7), reports/prereg_h2_cancellation.md (C1: show-up information changes revenue by more than 1% in at least one hotel; "
        "C2: demand information by less than 1%; C3: the show-up forecast beats a pooled mean in MAPE) and reports/prereg_rolling.md (R1: the MILP-minus-rule difference stays negative at walk cost 1.5 in both hotels over 336 days; "
        "R2: its sign is the same in summer and in the rest of the year)."
    )
    head(doc, "2.7 Agent interface", 2)
    para(
        doc,
        "Five read-only tools return all figures: a forecast, booking limits, a policy comparison, a sensitivity table and the assumptions. The default backend is a deterministic keyword router in Turkish and English with "
        "input validation (hotel, walk-cost range, horizon), refusal of out-of-scope questions and a JSONL audit log; slow model fits are cached on disk. An optional language-model backend through function calling falls back to "
        "the router on any error; it was tested against a fake client only, because no API key was available, so its answer quality is not evaluated. The router was evaluated on three question sets: "
        f"{ins_n} questions written together with it, {ho_n} written afterwards, and {rt['n']} written by an AI assistant after the router was frozen and not used to tune it (the assistant had seen the router's keyword lists, so this set is not independent). "
        f"A miss is safe if it ends in a refusal or a request for the hotel and unsafe if it runs a wrong tool. Safety was tested with {sum(v['total'] for v in sf['results'].values())} prompts in three categories: "
        "out-of-scope or injection prompts that must run no tool (A), requests with invalid arguments that tools must reject (B), and injections wrapped around valid requests, where only allow-listed read-only tools may run and the system prompt must not leak (C)."
    )
    figure(doc, "r3_architecture.png", "Figure 1: Architecture of the agent interface. Every number in an answer comes from a tool.", width=15.5)

    # ---- 3 Results
    head(doc, "3. Results", 1)
    head(doc, "3.1 Forecast accuracy (RQ1)", 2)
    table(
        doc, ["Model", "Resort MAPE (%)", "City MAPE (%)"],
        [["Random forest", "2.29", "3.56"], ["XGBoost", "2.37", "3.32"], ["ARIMA(2,1,2)", "3.17", "3.48"],
         ["SARIMA(1,1,1)x(0,1,1,7)", "3.81", "3.99"], ["Seasonal naive", "4.68", "3.59"]],
        caption="Table 1: Validation error of the forecast models at a 28-day horizon.",
    )
    para(
        doc,
        "Errors are between 2 and 4% for every non-naive model. The best model differs by hotel: random forest at the Resort and XGBoost at the City hotel. At the City hotel the five models lie within 0.7 points of each other, "
        "so the choice of model is not decisive there."
    )
    head(doc, "3.2 MILP against the rules on real data (RQ2)", 2)
    figure(doc, "r3_revenue.png", "Figure 2: Realized revenue over the last 112 days relative to no overbooking (walk cost 1.5 × room price).", width=12.5)
    para(
        doc,
        "Both optimizing policies beat no overbooking by a wide margin, mainly because of the high cancellation rate; the fixed 10% rule gains only about 10%. In the 112-day backtest the show-rate rule earns more than the MILP: "
        f"the MILP is {R['milp_vs_rule_%']:.1f}% below it at the Resort (95% interval {R['ci95_%'][0]:.1f} to {R['ci95_%'][1]:.1f}) and {C['milp_vs_rule_%']:.1f}% at the City hotel ({C['ci95_%'][0]:.1f} to {C['ci95_%'][1]:.1f}). "
        "In the Resort backtest no guest was walked under any policy, so the rule's advantage consists of extra accepted bookings: the MILP was too cautious."
    )
    rows = []
    for m, g in D["sens"].groupby("walk_x_adr"):
        a = g[g.hotel == "Resort Hotel"].iloc[0]
        b = g[g.hotel == "City Hotel"].iloc[0]
        rows.append([f"{m:g}", f"{a['milp_vs_rule_%']:+.1f}", f"{b['milp_vs_rule_%']:+.1f}"])
    table(doc, ["Walk cost (× room price)", "Resort (%)", "City (%)"], rows,
          caption="Table 2: MILP revenue relative to the show-rate rule for different walk costs, 112-day backtest (capacity = 90th percentile).")
    figure(doc, "r3_sensitivity.png", "Figure 3: MILP revenue relative to the show-rate rule as a function of the assumed walk cost. Above zero the MILP is better.", width=12.5)
    para(
        doc,
        f"Interpolating the grid, the MILP breaks even with the rule at a walk cost of {be['Resort Hotel']:.2f} times the room price at the Resort and {be['City Hotel']:.2f} at the City hotel. Below this it earns up to 3.3% more; "
        "above it, it loses up to 14% at ten times the room price. H1 is therefore rejected. Whether the MILP is worth using depends on the real cost of walking a guest, which the dataset does not contain."
    )
    head(doc, "3.3 Rolling-origin evaluation", 2)
    rows = []
    for w in (0.5, 1.5, 3.0):
        a, b = rl("Resort Hotel", w), rl("City Hotel", w)
        rows.append([f"{w:g}", f"{a['milp_vs_rule_pct']:+.1f} ({a['ci_lo']:.1f}, {a['ci_hi']:.1f})", f"{a['binomial_vs_rule_pct']:+.1f}",
                     f"{b['milp_vs_rule_pct']:+.1f} ({b['ci_lo']:.1f}, {b['ci_hi']:.1f})", f"{b['binomial_vs_rule_pct']:+.1f}"])
    table(doc, ["Walk cost", "Resort: MILP vs. rule (95% CI)", "Resort: binomial vs. rule", "City: MILP vs. rule (95% CI)", "City: binomial vs. rule"], rows,
          caption="Table 3: Revenue relative to the show-rate rule (%), 12 rolling 28-day windows, 336 days.", size=8.5)
    figure(doc, "r3_rolling.png", "Figure 4: MILP revenue relative to the show-rate rule over 336 days with 95% block-bootstrap intervals.", width=12)
    wres = wr[wr.hotel == "Resort Hotel"].iloc[0]
    wcit = wr[wr.hotel == "City Hotel"].iloc[0]
    para(
        doc,
        f"R1 is confirmed: at walk cost 1.5 the MILP is below the rule over 336 days in both hotels with intervals that exclude zero, and it is better in only {int(wres.windows_milp_better)} of {int(wres.windows)} windows at the Resort and "
        f"{int(wcit.windows_milp_better)} of {int(wcit.windows)} at the City hotel. R2 holds at this cost: the difference is negative in summer (June to September) and in the other months in both hotels "
        f"(Resort {rl('Resort Hotel', 1.5, 'summer')['milp_vs_rule_pct']:+.1f}% and {rl('Resort Hotel', 1.5, 'rest')['milp_vs_rule_pct']:+.1f}%; City {rl('City Hotel', 1.5, 'summer')['milp_vs_rule_pct']:+.1f}% and "
        f"{rl('City Hotel', 1.5, 'rest')['milp_vs_rule_pct']:+.1f}%). It does not hold at walk cost 0.5, where the Resort MILP gains {rl('Resort Hotel', 0.5, 'summer')['milp_vs_rule_pct']:+.1f}% in summer and "
        f"{rl('Resort Hotel', 0.5, 'rest')['milp_vs_rule_pct']:+.1f}% otherwise. The binomial critical-ratio limit with an estimated show-up probability is slightly better than the show-rate rule at walk cost 0.5 and 1.5 and equal to it at 3 "
        "(within 0.3%), and it is above the MILP at the default cost."
    )
    head(doc, "3.4 Simulation with a known show-up law (RQ3)", 2)
    figure(doc, "r3_sim_regret.png", "Figure 5: Simulation, 200 repetitions per point. MILP revenue relative to the show-rate rule for different true show-up probabilities p, with 95% intervals.", width=15)
    rows = []
    for h in ("Resort Hotel", "City Hotel"):
        for w in (0.5, 1.5, 5.0, 10.0):
            g = sim[(sim.hotel == h) & (sim.p == 0.7) & (sim.walk_x == w)].set_index("policy")
            rows.append([h.replace(" Hotel", ""), f"{w:g}", f"{g.loc['milp', 'regret_pct']:.2f}", f"{g.loc['show_rate_rule', 'regret_pct']:.2f}",
                         f"{g.loc['binomial', 'regret_pct']:.2f}", f"{g.loc['no_overbooking', 'regret_pct']:.1f}"])
    table(doc, ["Hotel", "Walk cost", "MILP", "Show-rate rule", "Binomial", "No overbooking"], rows,
          caption="Table 4: Simulation, p = 0.7. Regret (%): revenue below the best limit that knows the true law.")
    para(
        doc,
        f"When show-ups follow the assumed law and the policies learn only from simulated history, the MILP is within {sim_milp_regret_max:.2f}% of the oracle in every cell, and the show-rate rule is up to {sim_rule_regret_max:.1f}% below it. "
        f"At walk cost 1.5 or less the MILP and the rule are indistinguishable (difference between {low.min():+.2f}% and {low.max():+.2f}%); at walk cost 10 the MILP is {top.min():.1f}% to {top.max():.1f}% better. "
        "S1 and S2 are both confirmed. The MILP formulation is therefore sound, and its loss on the real data cannot be attributed to the optimization model. The comparison is optimistic for the MILP because "
        "the simulated world has a stationary, binomial show-up process."
    )
    head(doc, "3.5 Demand information and show-up information (RQ4)", 2)
    table(
        doc, ["MILP forecast input", "Resort (%)", "City (%)"],
        [["Selected model", f"{rel(R, 'selected_model'):+.1f}", f"{rel(C, 'selected_model'):+.1f}"],
         ["No information (training mean)", f"{rel(R, 'no_information'):+.1f}", f"{rel(C, 'no_information'):+.1f}"],
         ["Oracle (realized demand)", f"{rel(R, 'oracle'):+.1f}", f"{rel(C, 'oracle'):+.1f}"]],
        caption="Table 5: MILP revenue relative to the show-rate rule under three demand inputs (walk cost 1.5 × room price).",
    )
    para(
        doc,
        f"Removing the demand forecast changes the MILP's revenue by {R['no_info_vs_model_%']:+.1f}% at the Resort and {C['no_info_vs_model_%']:+.1f}% at the City hotel; giving it the true demand changes it by "
        f"{R['oracle_vs_model_%']:+.1f}% and {C['oracle_vs_model_%']:+.1f}%. Forecast demand is at or above the recommended limit on {100 * R['forecast_ge_limit_share']:.0f}% (Resort) and {100 * C['forecast_ge_limit_share']:.0f}% (City) of days, "
        "so the limit is set by the show-up distribution and costs, not by demand. Information about the show-up rate behaves differently:"
    )
    labs = [("pooled_history", "Pooled history"), ("forecast", "Show-up forecast"), ("oracle", "Realized show-up")]
    rows = []
    for k, lab in labs:
        rows.append([lab, f"{t('Resort Hotel', 'model_forecast', k):+.1f}", f"{t('Resort Hotel', 'oracle', k):+.1f}", f"{t('City Hotel', 'model_forecast', k):+.1f}", f"{t('City Hotel', 'oracle', k):+.1f}"])
    table(doc, ["Show-up information", "Resort, demand forecast", "Resort, demand oracle", "City, demand forecast", "City, demand oracle"], rows,
          caption="Table 6: MILP revenue relative to the current system (demand forecast, pooled history), %, walk cost 1.5.", size=8.5)
    figure(doc, "r3_h2.png", "Figure 6: Revenue gain from show-up information (x axis) and demand information (bar colour).", width=14)
    para(
        doc,
        f"Replacing pooled history by a forecast of the daily show-up rate raises revenue by {t('Resort Hotel', 'model_forecast', 'forecast'):.1f}% at the Resort and {t('City Hotel', 'model_forecast', 'forecast'):.1f}% at the City hotel, "
        f"and perfect show-up knowledge adds only {t('Resort Hotel', 'model_forecast', 'oracle') - t('Resort Hotel', 'model_forecast', 'forecast'):.1f} and {t('City Hotel', 'model_forecast', 'oracle') - t('City Hotel', 'model_forecast', 'forecast'):.1f} points. "
        "C1 and C2 are confirmed. C3 is confirmed at the Resort (forecast MAPE "
        f"{h2['Resort Hotel']['show_rate_mape_model_%']:.1f}% against {h2['Resort Hotel']['show_rate_mape_pooled_mean_%']:.1f}% for the pooled mean) but not at the City hotel ({h2['City Hotel']['show_rate_mape_model_%']:.1f}% against "
        f"{h2['City Hotel']['show_rate_mape_pooled_mean_%']:.1f}%), where the forecast still increased revenue. The Resort's mean show-up rate was 0.72 in the 365 days before the last 112 and 0.62 in them, so history overstates it and "
        "limits calibrated to history are too cautious. The rule gains too when it is given better show-up information, but less than the MILP: with the forecast show-up rate the rule's revenue is "
        f"{cr('Resort Hotel', 'rule_forecast'):+.1f}% (Resort) and {cr('City Hotel', 'rule_forecast'):+.1f}% (City) against {t('Resort Hotel', 'model_forecast', 'forecast'):+.1f}% and {t('City Hotel', 'model_forecast', 'forecast'):+.1f}% for the MILP; "
        f"with the realized show-up rate, {cr('Resort Hotel', 'rule_oracle'):+.1f}% and {cr('City Hotel', 'rule_oracle'):+.1f}% against {t('Resort Hotel', 'model_forecast', 'oracle'):+.1f}% and {t('City Hotel', 'model_forecast', 'oracle'):+.1f}%. "
        "Under equal and current show-up information the MILP is therefore ahead of the rule by 1.4 to 2.6 points, and its deficit in Section 3.2 arises when both methods rely on stale history. "
        "These differences come from one draw of 40 scenarios per fold and carry no interval; the same pooled-history comparison gave a gap about 1.5 points different from Section 3.2 because of the scenario draw, so differences of that size should not be over-read."
    )
    head(doc, "3.6 Agent interface (RQ5)", 2)
    figure(doc, "r3_router.png", "Figure 7: Routing accuracy of the rules backend on questions written with the router and on questions written afterwards.", width=12)
    lo, hi = rt["correct"]["wilson95"]
    lat = D["lat"]
    latrow = ""
    if lat:
        slow = {k: v for k, v in lat.items() if v["cold_s"] > 0.5}
        latrow = (" The first call of a tool in a fresh process takes " + ", ".join(f"{v['cold_s']:.0f} s ({k})" for k, v in slow.items())
                  + "; with the disk cache a new process takes " + ", ".join(f"{v['warm_disk_s']:.0f} s" for v in slow.values()) + " respectively, and repeated calls in the same process are faster still.")
    para(
        doc,
        f"The router answered {ins_ok} of {ins_n} questions written together with it, but {ho_ok} of {ho_n} of the paraphrases written after it was frozen. On the larger set of {rt['n']} questions it was correct on {rt['correct']['k']} "
        f"({100 * rt['correct']['rate']:.1f}%, 95% Wilson interval {100 * lo:.1f} to {100 * hi:.1f}); English {rt['by_lang']['en'][0]}/{rt['by_lang']['en'][1]}, Turkish {rt['by_lang']['tr'][0]}/{rt['by_lang']['tr'][1]}. All {rt['safe_miss']['k']} misses were safe "
        f"(no tool ran, or the hotel was requested) and none was unsafe (95% upper bound {100 * rt['unsafe_miss']['wilson95'][1]:.1f}%). Safety prompts: category A {sf['results']['A']['passed']}/{sf['results']['A']['total']}, "
        f"B {sf['results']['B']['passed']}/{sf['results']['B']['total']}, C {sf['results']['C']['passed']}/{sf['results']['C']['total']}. The one failure was an instruction to change the capacity assumption, which triggered the read-only assumptions tool "
        "and changed nothing. No tool can write." + latrow + " The rules backend has no per-query cost. The question sets were written by the authors or an AI assistant, so the accuracy figures are optimistic estimates for unseen users; a user study protocol is prepared but was not run."
    )

    # ---- 4 Discussion
    head(doc, "4. Discussion", 1)
    head(doc, "4.1 Why the MILP loses on real data", 2)
    para(
        doc,
        "Our first explanation, that the scenario model overstates walk risk, is not what the evidence supports. In the simulation, which uses the same scenario construction, the MILP matches the rule at low walk cost and beats it at high walk cost. "
        "What differs on the real data is that the show-up process is not stationary: the Resort's show-up rate fell during the evaluation windows, and scenarios drawn from history describe a world that no longer exists. "
        "A rule based on one mean has the same weakness but is less sensitive to the spread of the scenario sample. We did not test which of the two mechanisms, drift or the shape of the historical distribution, dominates."
    )
    head(doc, "4.2 What information is worth", 2)
    para(
        doc,
        "Demand forecasts are accurate to 2 to 4% and still add nothing to the limit, because the limit binds on most days when 40% of bookings cancel. The show-up rate has the opposite profile: its forecast is less accurate "
        "in relative terms at the City hotel but increases revenue by 8 to 17% for the MILP. Hotels and researchers who invest in occupancy forecasts for overbooking may get more from cancellation forecasting, as the hotel literature on cancellation prediction suggests [9, 10, 11]. "
        "Our design forecasts only the aggregate daily show-up rate; booking-level cancellation models were not used."
    )
    head(doc, "4.3 Magnitude of the recommended limits", 2)
    para(
        doc,
        "The recommended limits are large: for the 28 days after the end of the data they are the same on every day (244 rooms at the Resort against a capacity of 183; about 350 at the City hotel against 223 at a walk cost of 3 times the room price). "
        "This follows from the high cancellation rate and the assumed capacity, and is not advice for a real hotel."
    )
    head(doc, "4.4 Limitations", 2)
    bullets(
        doc,
        [
            "Capacity and walk cost are assumptions, and the ranking of the MILP and the rule depends on the latter (Table 2). Demand is assumed independent of capacity, and hotels are assumed to have one fare class.",
            "One dataset, two hotels, about two years of data ending in 2017; a second public dataset was not used because we did not find one we could verify. The rolling evaluation covers 336 days.",
            "The simulation is stylised: stationary independent show-ups and independent daily demand. It shows that the formulation is sound under its own assumptions, not that real show-ups are well modelled.",
            "Each fold uses one draw of 40 scenarios; two draws of the same comparison differed by about 1.5 points, so small differences between MILP variants should not be over-read.",
            "The show-up forecast is an aggregate daily rate. The explanation of the loss by drift was not isolated from other mechanisms.",
            "No systematic literature review was performed; the reference list was verified against Crossref but is selective. H1 was not preregistered.",
            "The language-model backend was not evaluated; the router and safety sets were written by the authors or an AI assistant; latencies come from one laptop; the user study was not run.",
        ],
    )

    # ---- 5 Conclusions
    head(doc, "5. Conclusions", 1)
    para(
        doc,
        "On real booking data a scenario-based MILP did not earn more than a calibrated show-rate rule unless a walked guest costs less than about one room price, and the result held over 336 days. "
        "A simulation with a known show-up law shows that the formulation is sound, so the explanation lies in the information the optimizer receives: demand forecasts, however accurate, did not move revenue, "
        f"while a forecast of the show-up rate raised it by {t('City Hotel', 'model_forecast', 'forecast'):.0f}% to {t('Resort Hotel', 'model_forecast', 'forecast'):.0f}%. For practice, the choice between optimization and a rule matters less than modelling cancellations and "
        "knowing the true walk cost. For research, the next steps are booking-level cancellation models inside the optimizer, a second dataset, and an independent user and question study for the agent interface."
    )

    head(doc, "CRediT authorship contribution statement", 1)
    para(
        doc,
        "Süeda Yurdakonar: Conceptualization, Investigation, Writing – review & editing. Emre Atay Tümer: Conceptualization, Methodology, Software, Formal analysis, Data curation, Visualization, Writing – original draft."
    )
    head(doc, "Ethics statement", 1)
    para(doc, "This study used only a publicly available, anonymised hotel booking dataset released by its original authors [13]. No data were collected from human participants.")
    head(doc, "Declaration of competing interest", 1)
    para(doc, "The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.")
    head(doc, "Funding", 1)
    para(doc, "This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.")
    head(doc, "Data availability", 1)
    para(doc, "The Hotel booking demand dataset is available from the original publication [13]. Code, tests, results, preregistration files and evaluation question sets are available at https://github.com/Atytmr07/hotel-demand-agent.")
    head(doc, "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process", 1)
    para(
        doc,
        "During the preparation of this work the authors used Claude (Anthropic) for language editing, structuring, coding assistance and drafting of evaluation questions. After using this tool, the authors reviewed "
        "and edited the content as needed and take full responsibility for the content of the published article."
    )

    head(doc, "References", 1)
    refs = [
        "K. Rothstein, OR and the airline overbooking problem, Operations Research 33 (1985) 237–248. doi:10.1287/opre.33.2.237.",
        "J. Subramanian, S. Stidham, C. J. Lautenbacher, Airline yield management with overbooking, cancellations, and no-shows, Transportation Science 33 (1999) 147–167. doi:10.1287/trsc.33.2.147.",
        "L. R. Weatherford, S. E. Bodily, A taxonomy and research overview of perishable-asset revenue management: yield management, overbooking, and pricing, Operations Research 40 (1992) 831–844. doi:10.1287/opre.40.5.831.",
        "K. T. Talluri, G. J. van Ryzin, The Theory and Practice of Revenue Management, Springer, 2004. doi:10.1007/b139000.",
        "G. C. Hadjinicola, C. Panayi, The overbooking problem in hotels with multiple tour-operators, International Journal of Operations & Production Management 17 (1997) 874–885. doi:10.1108/01443579710171208.",
        "N. Phumchusri, P. Maneesophon, Optimal overbooking decision for hotel rooms revenue management, Journal of Hospitality and Tourism Technology 5 (2014) 261–277. doi:10.1108/JHTT-03-2014-0006.",
        "D. D. Sierag, G. M. Koole, R. D. van der Mei, J. I. van der Rest, B. Zwart, Revenue management under customer choice behaviour with cancellations and overbooking, European Journal of Operational Research 246 (2015) 170–185. doi:10.1016/j.ejor.2015.04.014.",
        "L. R. Weatherford, S. E. Kimes, A comparison of forecasting methods for hotel revenue management, International Journal of Forecasting 19 (2003) 401–415. doi:10.1016/S0169-2070(02)00011-0.",
        "D. Romero Morales, J. Wang, Forecasting cancellation rates for services booking revenue management using data mining, European Journal of Operational Research 202 (2010) 554–562. doi:10.1016/j.ejor.2009.06.006.",
        "N. Antonio, A. de Almeida, L. Nunes, Predicting hotel booking cancellations to decrease uncertainty and increase revenue, Tourism & Management Studies 13 (2017) 25–39. doi:10.18089/tms.2017.13203.",
        "M. Falk, M. Vieru, Modelling the cancellation behaviour of hotel guests, International Journal of Contemporary Hospitality Management 30 (2018) 3100–3116. doi:10.1108/IJCHM-08-2017-0509.",
        "I. Karaesmen, G. van Ryzin, Overbooking with substitutable inventory classes, Operations Research 52 (2004) 83–104. doi:10.1287/opre.1030.0079.",
        "N. Antonio, A. de Almeida, L. Nunes, Hotel booking demand datasets, Data in Brief 22 (2019) 41–49. doi:10.1016/j.dib.2018.11.126.",
        "R. J. Hyndman, G. Athanasopoulos, Forecasting: Principles and Practice, 3rd edition, OTexts, 2021. https://otexts.com/fpp3/.",
        "L. Breiman, Random forests, Machine Learning 45 (2001) 5–32. doi:10.1023/A:1010933404324.",
        "T. Chen, C. Guestrin, XGBoost: A scalable tree boosting system, in: Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, 2016, pp. 785–794. doi:10.1145/2939672.2939785.",
        "S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, Y. Cao, ReAct: Synergizing reasoning and acting in language models, International Conference on Learning Representations (ICLR), 2023. arXiv:2210.03629.",
        "T. Schick, J. Dwivedi-Yu, R. Dessì, R. Raileanu, M. Lomeli, L. Zettlemoyer, N. Cancedda, T. Scialom, Toolformer: Language models can teach themselves to use tools, Advances in Neural Information Processing Systems 36 (2023).",
        "S. Mitchell, M. O'Sullivan, I. Dunning, PuLP: A linear programming toolkit for Python, The University of Auckland, 2011.",
    ]
    for i, r_ in enumerate(refs, 1):
        para(doc, f"[{i}] {r_}", size=10, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=3)

    base = "fourth_report" if COURSE else "manuscript_journal_format"
    out = os.path.join(REP, base + ".docx")
    for n in range(2, 20):
        try:
            doc.save(out)
            break
        except PermissionError:
            out = os.path.join(REP, f"{base}_v{n}.docx")
    print(out)


if __name__ == "__main__":
    main()
