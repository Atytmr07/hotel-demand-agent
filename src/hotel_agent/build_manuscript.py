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
    for name, sup, last in (("Süeda Yurdakonar", "a", False), ("Emre Atay Tümer", "a" if COURSE else "a,∗", True)):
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
        "info": {(h, q): J(f"information_{h.split()[0].lower()}{'' if q == 0.9 else f'_q{100 * q:.0f}'}.json") for h in ("Resort Hotel", "City Hotel") for q in (0.9, 0.7, 0.5)},
        "router": J("router_eval.json"), "safety": J("safety_eval.json"), "ev": evaluate(),
    }
    d["sens"] = d["sens"][d["sens"].capacity_q == 0.9]
    lat = os.path.join(REP, "latency.json")
    d["lat"] = J("latency.json") if os.path.exists(lat) else None
    return d


REFS = {
    "beckmann": "M. J. Beckmann, Decision and team problems in airline reservations, Econometrica 26 (1958) 134–145. doi:10.2307/1907387.",
    "rothstein85": "M. Rothstein, OR and the airline overbooking problem, Operations Research 33 (1985) 237–248. doi:10.1287/opre.33.2.237.",
    "subramanian": "J. Subramanian, S. Stidham, C. J. Lautenbacher, Airline yield management with overbooking, cancellations, and no-shows, Transportation Science 33 (1999) 147–167. doi:10.1287/trsc.33.2.147.",
    "karaesmen": "I. Karaesmen, G. van Ryzin, Overbooking with substitutable inventory classes, Operations Research 52 (2004) 83–104. doi:10.1287/opre.1030.0079.",
    "weatherford92": "L. R. Weatherford, S. E. Bodily, A taxonomy and research overview of perishable-asset revenue management: yield management, overbooking, and pricing, Operations Research 40 (1992) 831–844. doi:10.1287/opre.40.5.831.",
    "talluri": "K. T. Talluri, G. J. van Ryzin, The Theory and Practice of Revenue Management, Springer, 2004. doi:10.1007/b139000.",
    "rothstein74": "M. Rothstein, Hotel overbooking as a Markovian sequential decision process, Decision Sciences 5 (1974) 389–404. doi:10.1111/j.1540-5915.1974.tb00624.x.",
    "liberman": "V. Liberman, U. Yechiali, On the hotel overbooking problem: an inventory system with stochastic cancellations, Management Science 24 (1978) 1117–1126. doi:10.1287/mnsc.24.11.1117.",
    "bitran": "G. R. Bitran, S. M. Gilbert, Managing hotel reservations with uncertain arrivals, Operations Research 44 (1996) 35–49. doi:10.1287/opre.44.1.35.",
    "hadjinicola": "G. C. Hadjinicola, C. Panayi, The overbooking problem in hotels with multiple tour-operators, International Journal of Operations & Production Management 17 (1997) 874–885. doi:10.1108/01443579710171208.",
    "phumchusri": "N. Phumchusri, P. Maneesophon, Optimal overbooking decision for hotel rooms revenue management, Journal of Hospitality and Tourism Technology 5 (2014) 261–277. doi:10.1108/JHTT-03-2014-0006.",
    "sierag": "D. D. Sierag, G. M. Koole, R. D. van der Mei, J. I. van der Rest, B. Zwart, Revenue management under customer choice behaviour with cancellations and overbooking, European Journal of Operational Research 246 (2015) 170–185. doi:10.1016/j.ejor.2015.04.014.",
    "lan": "Y. Lan, M. O. Ball, I. Z. Karaesmen, Regret in overbooking and fare-class allocation for single leg, Manufacturing & Service Operations Management 13 (2011) 194–208. doi:10.1287/msom.1100.0316.",
    "noone": "B. M. Noone, C. H. Lee, Hotel overbooking: the effect of overcompensation on customers' reactions to denied service, Journal of Hospitality & Tourism Research 35 (2011) 334–357. doi:10.1177/1096348010382238.",
    "demiguel": "V. DeMiguel, L. Garlappi, R. Uppal, Optimal versus naive diversification: how inefficient is the 1/N portfolio strategy?, Review of Financial Studies 22 (2009) 1915–1953. doi:10.1093/rfs/hhm075.",
    "smith": "J. E. Smith, R. L. Winkler, The optimizer's curse: skepticism and postdecision surprise in decision analysis, Management Science 52 (2006) 311–322. doi:10.1287/mnsc.1050.0451.",
    "weatherford03": "L. R. Weatherford, S. E. Kimes, A comparison of forecasting methods for hotel revenue management, International Journal of Forecasting 19 (2003) 401–415. doi:10.1016/S0169-2070(02)00011-0.",
    "morales": "D. Romero Morales, J. Wang, Forecasting cancellation rates for services booking revenue management using data mining, European Journal of Operational Research 202 (2010) 554–562. doi:10.1016/j.ejor.2009.06.006.",
    "antonio17": "N. Antonio, A. de Almeida, L. Nunes, Predicting hotel booking cancellations to decrease uncertainty and increase revenue, Tourism & Management Studies 13 (2017) 25–39. doi:10.18089/tms.2017.13203.",
    "falk": "M. Falk, M. Vieru, Modelling the cancellation behaviour of hotel guests, International Journal of Contemporary Hospitality Management 30 (2018) 3100–3116. doi:10.1108/IJCHM-08-2017-0509.",
    "sanchez": "A. J. Sánchez-Medina, E. C-Sánchez, Using machine learning and big data for efficient forecasting of hotel booking cancellations, International Journal of Hospitality Management 89 (2020) 102546. doi:10.1016/j.ijhm.2020.102546.",
    "elmachtoub": "A. N. Elmachtoub, P. Grigas, Smart “predict, then optimize”, Management Science 68 (2022) 9–26. doi:10.1287/mnsc.2020.3922.",
    "antonio19": "N. Antonio, A. de Almeida, L. Nunes, Hotel booking demand datasets, Data in Brief 22 (2019) 41–49. doi:10.1016/j.dib.2018.11.126.",
    "react": "S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, Y. Cao, ReAct: Synergizing reasoning and acting in language models, International Conference on Learning Representations (ICLR), 2023. arXiv:2210.03629.",
    "toolformer": "T. Schick, J. Dwivedi-Yu, R. Dessì, R. Raileanu, M. Lomeli, L. Zettlemoyer, N. Cancedda, T. Scialom, Toolformer: Language models can teach themselves to use tools, Advances in Neural Information Processing Systems 36 (2023). arXiv:2302.04761.",
    "hyndman": "R. J. Hyndman, G. Athanasopoulos, Forecasting: Principles and Practice, 3rd edition, OTexts, 2021. https://otexts.com/fpp3/.",
    "breiman": "L. Breiman, Random forests, Machine Learning 45 (2001) 5–32. doi:10.1023/A:1010933404324.",
    "xgboost": "T. Chen, C. Guestrin, XGBoost: A scalable tree boosting system, in: Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, 2016, pp. 785–794. doi:10.1145/2939672.2939785.",
    "saa": "A. J. Kleywegt, A. Shapiro, T. Homem-de-Mello, The sample average approximation method for stochastic discrete optimization, SIAM Journal on Optimization 12 (2002) 479–502. doi:10.1137/S1052623499363220.",
    "pulp": "S. Mitchell, M. O'Sullivan, I. Dunning, PuLP: A linear programming toolkit for Python, The University of Auckland, 2011.",
}


def main():
    D = load()
    ev, ex, sim, roll, h2, rt, sf, lat = D["ev"], D["ex"], D["sim"], D["roll"], D["h2"], D["router"], D["safety"], D["lat"]
    order = []

    def cite(*keys):  # numbers follow the order of first appearance
        for k in keys:
            if k not in order:
                order.append(k)
        return "[" + ", ".join(str(n) for n in sorted(order.index(k) + 1 for k in keys)) + "]"

    RH, CH = "Resort Hotel", "City Hotel"
    HS = (RH, CH)
    info = {h: D["info"][h, 0.9] for h in HS}
    W = lambda h, w="1.5", q=0.9: D["info"][h, q]["walks"][str(w)]
    nz = lambda x: 0.0 if abs(x) < 0.05 else x  # no "-0.0" in print
    pt = lambda v: f"{nz(v[0]):+.1f}" if nz(v[0]) else "0.0"
    ci = lambda v: f"{pt(v)} ({nz(v[1]):.1f}, {nz(v[2]):.1f})"
    ct = lambda v: f"{pt(v)}% (95% interval {nz(v[1]):.1f} to {nz(v[2]):.1f})"
    vs = lambda h, n, w="1.5", q=0.9: W(h, w, q)["vs_pooled_rule"][n]
    eq = lambda h, n, w="1.5": W(h, w)["equal_info"][n]
    rl = lambda h, w, sub="all": roll[(roll.hotel == h) & (roll.walk_x == w) & (roll.subset == sub)].iloc[0]
    wins = {h: roll[(roll.subset == "windows") & (roll.hotel == h)].iloc[0] for h in HS}
    tb = lambda h, k, kk: h2[h]["table"][f"{k}|{kk}"]["vs_baseline_%"]
    dep = {h: info[h]["dependence"] for h in HS}
    ms, rs = sim[sim.policy == "milp"], sim[sim.policy == "show_rate_rule"]
    low, top = ms[ms.walk_x <= 1.5].vs_rule_pct, ms[ms.walk_x == 10].vs_rule_pct

    doc = Document()
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.5)
        s.top_margin = s.bottom_margin = Cm(2.4)
        fp = s.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        page_number(fp)
    P = lambda text, **k: para(doc, text, **k)
    H1, H2 = (lambda t: head(doc, t, 1)), (lambda t: head(doc, t, 2))

    P("When Does Optimization Beat a Simple Rule? Show-Up Uncertainty and Overbooking on Real Hotel Booking Data",
      size=17, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    authors_line(doc)
    P("ᵃ Department of Industrial Engineering, Antalya Bilim University, Çıplaklı Mah. Farabi Cad. No: 23, Döşemealtı, Antalya, 07190, Türkiye",
      size=9.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    _border(P("", size=4, space_after=4), "000000", 6)
    H1("Abstract")
    P("Hotels overbook because many guests cancel. The booking limit can be set by a stochastic optimization model or by a one-line rule that divides capacity by the average show-up rate. "
      "We compare the two on 119,390 real bookings from two hotels, over 12 rolling 28-day windows (336 days). When both use all past show-up rates and the cost of walking a guest is 1.5 room prices, "
      f"a scenario-based mixed-integer program (MILP) earns {-rl(RH, 1.5)['milp_vs_rule_pct']:.1f}% less than the rule at the resort hotel and {-rl(CH, 1.5)['milp_vs_rule_pct']:.1f}% less at the city hotel. "
      "If demand and show-ups are independent, the optimal limit does not depend on demand at all, and the MILP differs from the rule only through a hedge against the spread of show-up rates. "
      f"In the data the two are negatively correlated ({dep[RH]['corr_test']:.2f} and {dep[CH]['corr_test']:.2f}): show-up rates are high on days with few bookings, when no guest would be walked, so the hedge costs revenue and prevents little. "
      f"Giving the MILP past days as demand and show-up pairs removes the loss and puts it {vs(RH, 'milp_paired')[0]:.1f}% and {vs(CH, 'milp_paired')[0]:.1f}% above the rule. "
      f"Averaging only the last 28 days improves the rule itself by {vs(RH, 'rule_recent28')[0]:.1f}% and {vs(CH, 'rule_recent28')[0]:.1f}%. "
      "Capacity is not in the data and must be assumed; at our default, accepting every request performs as well as perfect show-up information, and the gains of the paired model shrink when capacity is tighter. "
      "The loss of the independent MILP remains at every capacity tested.")
    P("Keywords: overbooking; revenue management; stochastic programming; cancellations; simple rules; demand forecasting", size=10.5, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    _border(P("", size=4, space_after=2), "000000", 6)
    if COURSE:
        P("Süeda Yurdakonar (230203006), Emre Atay Tümer (240203054). IE 4023, 4th report, December 2026.", size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    else:
        P("∗Corresponding author. Email: emreatay.tumer@std.antalya.edu.tr (Emre Atay Tümer); Süeda Yurdakonar: [email to be added].", size=9, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)
        P(f"Preprint submitted to {JOURNAL_NAME}, December 2026", size=9, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)

    H1("1. Introduction")
    H2("1.1 Overbooking under cancellations")
    P("A hotel that accepts no more reservations than it has rooms loses revenue whenever a guest cancels or does not arrive. Overbooking recovers part of that loss at the risk of walking guests, that is, relocating them at a cost. "
      f"The problem was first studied for airlines {cite('beckmann', 'rothstein85', 'subramanian', 'karaesmen')} and is a standard part of revenue management {cite('weatherford92', 'talluri')}. "
      f"For hotels it has been modelled as a sequential decision process {cite('rothstein74')}, as an inventory system with stochastic cancellations {cite('liberman')}, with uncertain arrivals on the target date {cite('bitran')}, "
      f"with several tour operators {cite('hadjinicola')} and with customer choice {cite('sierag')}. For one room type a closed-form optimal level is known, which depends on the walking cost, the cost of an empty room and the observed cancellation distribution {cite('phumchusri')}. "
      f"Other work replaces the distributions by intervals and minimizes regret {cite('lan')}. Walking also has effects beyond the direct cost: denied service affects customer satisfaction and later spending {cite('noone')}.")
    H2("1.2 Simple rules and optimization")
    P("Practice often uses a rule instead: divide capacity by the average show-up rate. That a simple rule can match or beat an optimized decision out of sample is well documented elsewhere. In portfolio choice, equal weights are hard to beat because "
      f"the inputs of the optimizer are estimated with error {cite('demiguel')}, and decisions chosen because they look best are expected to disappoint {cite('smith')}. We are not aware of a test of this question for hotel overbooking on public booking data, but we did not carry out a systematic review.")
    H2("1.3 Which forecast matters")
    P(f"Hotel forecasting research covers demand {cite('weatherford03')} and, increasingly, cancellations {cite('morales', 'antonio17', 'falk', 'sanchez')}. A forecast is worth what it changes in the decision, not its accuracy {cite('elmachtoub')}. "
      "We therefore ask which information the booking limit actually uses.")
    H2("1.4 Research questions and contributions")
    bullets(doc, [
        "RQ1. How accurately can daily occupancy and show-up rates be forecast 28 days ahead?",
        "RQ2. Does a scenario-based MILP earn more than the show-rate rule on real data, and how does this depend on the walk cost?",
        "RQ3. If the MILP loses, is its formulation at fault, or the way uncertainty is described to it?",
        "RQ4. What are demand information and show-up information worth to each method?",
        "RQ5. Do the answers survive other capacity assumptions?"])
    P("The contributions are: (i) an out-of-sample comparison over 336 days with uncertainty intervals; (ii) a short proposition that explains when demand information is irrelevant and what separates the MILP from the rule; "
      "(iii) evidence that drawing demand and show-ups independently causes the loss, and that keeping past days as pairs repairs it; (iv) a check showing how strongly such benchmarks depend on the assumed capacity; and (v) open code, "
      "including a tool-calling interface through which the analysis can be queried.")

    H1("2. Methods")
    H2("2.1 Data")
    P(f"We use the Hotel booking demand datasets {cite('antonio19')}: 119,390 bookings of a resort hotel and a city hotel in Portugal, July 2015 to August 2017. Bookings are turned into daily occupied rooms by adding arrivals and subtracting departures. "
      "The first 14 days and the days after the last arrival are removed because stays outside the data distort them, which leaves 779 days. The gross series counts all bookings, cancelled ones included, and represents demand. The net series excludes cancelled bookings. "
      "Their daily ratio is the show-up rate; it combines cancellations and no-shows, whenever they occurred.")
    H2("2.2 Forecasting")
    P(f"Five models are compared at a direct 28-day horizon: seasonal naive, ARIMA(2,1,2) and SARIMA(1,1,1)x(0,1,1,7) {cite('hyndman')}, random forest {cite('breiman')} and XGBoost {cite('xgboost')} with lagged features. "
      "The model with the lowest mean absolute percentage error (MAPE) in forward-chaining validation is selected by code, always on data before the evaluation period.")
    H2("2.3 Booking-limit model")
    P("For each day the hotel chooses an integer booking limit L. In a scenario with gross demand G and show-up rate q, accepted bookings are A = min(L, G), arrivals are qA, sold rooms are min(qA, C) and walked guests are max(qA − C, 0), with C the capacity. "
      "Revenue is the room price p times rooms sold minus the walk cost w times walked guests. The MILP maximizes average revenue over 40 scenarios per day, drawn from past forecast errors and, independently, from past show-up rates; it is a sample average approximation "
      f"{cite('saa')}. The minimum is linearized with binary variables and the model is implemented in PuLP with the CBC solver {cite('pulp')}. L is the only integer decision, with 0 ≤ L ≤ 2C, so enumerating L finds the same optimum; tests confirm this and the experiments use enumeration. "
      "When no demand scenario reaches the limit, several limits are optimal and we take the one closest to the limit for unlimited demand.")
    H2("2.4 What the optimal limit depends on")
    P("Proposition. If G and q are independent, the limit L* that maximizes expected revenue under unlimited demand is optimal for every distribution of G.")
    P("Proof. Let f(a) be the expected revenue from a accepted bookings, the expectation being over q. Revenue is concave in arrivals and arrivals are linear in a, so f is concave and has a maximizer L*. Then f does not decrease up to L* and does not increase after it. "
      "For any demand g and any limit L, min(L*, g) is therefore at least as good as min(L, g). Independence means that f is the same function for every g, so averaging over G keeps the inequality.")
    P("Two consequences follow. First, under independence a demand forecast has no value for the limit, however accurate it is. Second, the first-order condition sets L* so that the show-up-weighted probability of exceeding capacity equals p/(p + w). "
      "If q does not vary, L* = C/q, which is the show-rate rule. The MILP and the rule then differ only by a hedge against the spread of q: at w = p the limit sits near capacity divided by the median rate, and a higher walk cost lowers it further.")
    H2("2.5 Compared policies")
    P("The show-rate rule sets L to capacity divided by the mean past show-up rate. The other baselines are no overbooking, a fixed 10% rule, accepting every request, and a binomial critical-ratio limit that treats show-ups as independent across bookings with one estimated probability. "
      "Both the MILP and the rule are given four levels of show-up information: all past days, the last 28 days, a daily forecast, and the realized daily rate (an upper bound). Each method receives the same daily values, and the MILP also receives the spread. "
      "A paired MILP uses the past days themselves as scenarios, each with its own demand and show-up rate, so the dependence between them is kept and no forecast is needed.")
    H2("2.6 Assumptions")
    P("The data contain no capacity. We set it to the 90th percentile of net daily occupancy (183 rooms at the resort, 223 at the city hotel) and repeat the main comparison at the 70th and 50th percentiles. The percentile uses the whole series; computed only on data before the evaluation it would be 183 and 222. "
      "The room price is the mean daily rate of completed stays (about 93 and 108 in the currency of the data) and is constant. The walk cost is a multiple of the price, varied from 0.5 to 10 because we found no empirical estimate; 1.5 is the default. "
      "Observed bookings are taken as demand, although requests the hotels refused are not recorded.")
    H2("2.7 Evaluation, simulation and preregistration")
    P("The main evaluation uses 12 consecutive 28-day windows (336 days); every window uses only earlier data. Realized revenue is computed from the actual demand and show-up rate. Intervals come from resampling the daily revenue differences in blocks of 7 days (2,000 draws); they do not cover uncertainty in the assumptions. "
      "A shorter backtest on the last 112 days was run first. In the simulation, demand is negative binomial around the smoothed real series, every booking shows up independently with probability 0.5, 0.6, 0.7 or 0.8, policies see 365 simulated past days, and 200 repetitions are compared with the best limit for the true law.")
    P("Hypotheses for the simulation (S1: the MILP's regret is within 2 points of the rule's at walk costs of 1.5 or more; S2: it is at most 1 point below the rule at 1.5 for probabilities 0.6 and 0.7), for a 112-day information experiment (C1: show-up information changes revenue by more than 1% in at least one hotel; "
      "C2: demand information by less than 1%; C3: the show-up forecast has a lower MAPE than the past mean) and for the rolling evaluation (R1: the MILP stays below the rule at 1.5 in both hotels; R2: the sign is the same in summer and the rest of the year) were committed to the public repository before the code was run. "
      "The equal-information, paired and capacity analyses were designed after seeing those results and are exploratory.")
    P("Two implementation errors were found in a later audit and corrected: the first version took the smallest of several optimal limits, which turned demand away for no reason, and it scaled show-up forecast errors wrongly, which overstated the value of the show-up forecast. All results here are from the corrected code. No verdict on a preregistered hypothesis changed. "
      "The original outputs are kept in the repository.")

    H1("3. Results")
    H2("3.1 Forecast accuracy (RQ1)")
    table(doc, ["Model", "Resort MAPE (%)", "City MAPE (%)"],
          [["Random forest", "2.29", "3.56"], ["XGBoost", "2.37", "3.32"], ["ARIMA(2,1,2)", "3.17", "3.48"], ["SARIMA(1,1,1)x(0,1,1,7)", "3.81", "3.99"], ["Seasonal naive", "4.68", "3.59"]],
          caption="Table 1: Validation error of the forecasts of net occupancy, 28-day horizon, four folds.")
    m = {h: info[h]["show_mape_%"] for h in HS}
    P(f"Occupancy forecasts are accurate to 2 to 5% (Table 1). Show-up rates are harder. Over the 336 days the selected model has a MAPE of {m[RH]['forecast']:.1f}% at the resort and {m[CH]['forecast']:.1f}% at the city hotel, "
      f"against {m[RH]['recent28']:.1f}% and {m[CH]['recent28']:.1f}% for the plain mean of the last 28 days and {m[RH]['pooled']:.1f}% and {m[CH]['pooled']:.1f}% for the mean of all past days. The recent mean is at least as good as the models.")
    H2("3.2 MILP against the rule on real data (RQ2)")
    rows = []
    for w in (0.5, 1.5, 3.0):
        r = [f"{w:g}"]
        for h in HS:
            a = rl(h, w)
            r += [f"{a['milp_vs_rule_pct']:+.1f} ({a['ci_lo']:.1f}, {a['ci_hi']:.1f})", f"{a['binomial_vs_rule_pct']:+.1f}"]
        rows.append(r)
    table(doc, ["Walk cost (× price)", "Resort: MILP (95% CI)", "Resort: binomial", "City: MILP (95% CI)", "City: binomial"], rows,
          caption="Table 2: Revenue relative to the show-rate rule (%), 336 days, all policies using all past show-up rates.", size=8.5)
    P(f"At the default walk cost the MILP earns less than the rule in both hotels (Table 2), and it is ahead in only {int(wins[RH].windows_milp_better)} of 12 windows at each hotel. R1 is confirmed. R2 is confirmed at this walk cost: the difference is "
      f"{rl(RH, 1.5, 'summer')['milp_vs_rule_pct']:+.1f}% in summer and {rl(RH, 1.5, 'rest')['milp_vs_rule_pct']:+.1f}% otherwise at the resort, and {rl(CH, 1.5, 'summer')['milp_vs_rule_pct']:+.1f}% and {rl(CH, 1.5, 'rest')['milp_vs_rule_pct']:+.1f}% at the city hotel. "
      f"The loss grows with the walk cost. The MILP is ahead only at a walk cost of half a room price, and there clearly only at the resort. The first 112-day backtest gave the same picture ({ex[RH]['milp_vs_rule_%']:.1f}% and {ex[CH]['milp_vs_rule_%']:.1f}% at 1.5). "
      "The binomial limit, which ignores day-to-day variation of the show-up rate, stays within 2% of the rule. All of these policies earn far more than no overbooking (Fig. 1).")
    figure(doc, "r3_revenue.png", "Figure 1: Realized revenue relative to no overbooking, last 112 days, walk cost 1.5 × room price.", width=11.5)
    H2("3.3 Is the formulation at fault? (RQ3)")
    rows = []
    for h in HS:
        for w in (0.5, 1.5, 5.0, 10.0):
            g = sim[(sim.hotel == h) & (sim.p == 0.7) & (sim.walk_x == w)].set_index("policy")
            rows.append([h.replace(" Hotel", ""), f"{w:g}"] + [f"{g.loc[k, 'regret_pct']:.2f}" for k in ("milp", "show_rate_rule", "binomial")] + [f"{g.loc['no_overbooking', 'regret_pct']:.1f}"])
    table(doc, ["Hotel", "Walk cost", "MILP", "Show-rate rule", "Binomial", "No overbooking"], rows, caption="Table 3: Simulation, true show-up probability 0.7. Revenue lost relative to the best limit for the true law (%).", size=8.5)
    P(f"When show-ups follow the assumed law, the MILP is within {ms.regret_pct.max():.2f}% of the best limit in every cell, while the rule loses up to {rs.regret_pct.max():.1f}% (Table 3 shows one probability). Up to a walk cost of 1.5 the two differ by at most {low.abs().max():.2f}%; "
      f"at 10 the MILP is {top.min():.1f}% to {top.max():.1f}% ahead (Fig. 2). S1 and S2 are confirmed. The simulation has stationary show-ups that are independent of demand, so it shows that the model works when its assumptions hold. It cannot show whether they hold in the data.")
    figure(doc, "r3_sim_regret.png", "Figure 2: Simulation, 200 repetitions per point. MILP revenue relative to the show-rate rule for four true show-up probabilities, with 95% intervals.", width=15)
    P("On the real data the loss comes entirely from the hedge. If the MILP is given the past mean show-up rate without its spread, its revenue is within 0.1% of the rule's at every walk cost, as Section 2.4 predicts. "
      f"The hedge fails because the independence assumption fails. The correlation between daily gross demand and the show-up rate is {dep[RH]['corr_test']:.2f} at the resort and {dep[CH]['corr_test']:.2f} at the city hotel over the 336 days, and it was already {dep[RH]['corr_history']:.2f} and {dep[CH]['corr_history']:.2f} before them. "
      "High show-up rates occur on days with few bookings, when the hotel would not fill anyway. An MILP with independent draws combines high show-up rates with high demand, a case that is rare in the data, and lowers the limit to protect against it.")
    P(f"The paired MILP tests this explanation. At walk cost 1.5 it earns {ct(vs(RH, 'milp_paired'))} relative to the rule at the resort and {ct(vs(CH, 'milp_paired'))} at the city hotel, "
      f"which is {W(RH)['paired_vs_independent']['pooled'][0]:.1f}% and {W(CH)['paired_vs_independent']['pooled'][0]:.1f}% more than the MILP with independent draws from the same past days. Its advantage over the rule hardly changes with the walk cost (Fig. 3), for a reason given in Section 3.5.")
    figure(doc, "r3_info.png", "Figure 3: Revenue relative to the show-rate rule that uses all past days, 336 days, by walk cost (capacity = 90th percentile of net occupancy).", width=15)
    H2("3.4 Value of information (RQ4)")
    labs = [("pooled", "All past days"), ("recent28", "Last 28 days"), ("forecast", "Daily forecast"), ("oracle_daily", "Realized rate")]
    table(doc, ["Hotel", "Show-up information", "Rule", "MILP", "MILP − rule (95% CI)"],
          [[h.replace(" Hotel", ""), l, pt(vs(h, "rule_" + k)), pt(vs(h, "milp_" + k)), ci(eq(h, k))] for h in HS for k, l in labs],
          caption="Table 4: Revenue relative to the rule with all past days (%), and MILP relative to the rule with the same information. Walk cost 1.5, 336 days, 2,000 scenarios.", size=9)
    P(f"Demand information is worth little, as the proposition implies for the MILP with independent draws. In the preregistered 112-day experiment, replacing the demand forecast by true demand changed revenue by {nz(tb(RH, 'oracle', 'pooled_history')):.1f}% and {tb(CH, 'oracle', 'pooled_history'):+.1f}% (C2 confirmed); the small remainder is sampling noise and ties. "
      f"Perfect show-up information raised it by {tb(RH, 'model_forecast', 'oracle'):.1f}% and {tb(CH, 'model_forecast', 'oracle'):.1f}% (C1 confirmed). The show-up forecast had a lower MAPE than the past mean at the resort ({h2[RH]['show_rate_mape_model_%']:.1f}% against {h2[RH]['show_rate_mape_pooled_mean_%']:.1f}%) "
      f"but not at the city hotel ({h2[CH]['show_rate_mape_model_%']:.1f}% against {h2[CH]['show_rate_mape_pooled_mean_%']:.1f}%), so C3 holds only at the resort.")
    P(f"Over 336 days, both methods gain from current show-up information (Table 4). The simplest update, averaging the last 28 days, improves the rule by {ct(vs(RH, 'rule_recent28'))} and {ct(vs(CH, 'rule_recent28'))}. The daily forecast does no better than this for the rule at the resort and worse at the city hotel. "
      "Given the same information, the MILP with independent draws is not ahead of the rule at the default walk cost at any level. With the realized rate there is nothing left to hedge, so the two coincide at the resort; at the city hotel the MILP is lower only because its limit may not exceed 2C, which matters on days with show-up rates below 0.5.")
    H2("3.5 Capacity (RQ5)")
    rows = []
    for h in HS:
        for q in (0.9, 0.7, 0.5):
            for w in ("1.5", "3.0"):
                rows.append([h.replace(" Hotel", ""), f"{100 * q:.0f}th", f"{100 * D['info'][h, q]['share_net_above_capacity']:.0f}", f"{float(w):g}"]
                            + [pt(vs(h, n, w, q)) for n in ("milp_pooled", "milp_paired", "accept_all", "rule_oracle_daily")])
    table(doc, ["Hotel", "Capacity percentile", "Days over C (%)", "Walk cost", "MILP", "Paired MILP", "Accept all", "Realized rate"], rows,
          caption="Table 5: Revenue relative to the show-rate rule (%) for three assumed capacities. Days over C is the share of days on which net occupancy exceeds the capacity if every request is accepted; Realized rate is the rule with the realized daily show-up rate.", size=8.5)
    P("The assumed capacity decides how much risk there is to manage. At the 90th percentile, net occupancy exceeds capacity on 6 to 7% of the days even if every request is accepted, and by few rooms. Accepting everything then earns as much as the rule with the realized show-up rate (Table 5), "
      "and the paired MILP does well because it learns from history that a limit is hardly needed. This is why its result does not react to the walk cost.")
    P(f"With capacity at the median the trade-off is real, and accepting everything loses {-vs(CH, 'accept_all', '3.0', 0.5)[0]:.1f}% at the city hotel at a walk cost of 3. Two findings remain. The MILP with independent draws is below the rule at every capacity and at both walk costs, with intervals that exclude zero. "
      f"At the median the paired MILP is above it at the resort by {vs(RH, 'milp_paired', '1.5', 0.5)[0]:.1f}% at a walk cost of 1.5 and {vs(RH, 'milp_paired', '3.0', 0.5)[0]:.1f}% at 3, but level with it at the city hotel ({ci(vs(CH, 'milp_paired', '1.5', 0.5))} and {ci(vs(CH, 'milp_paired', '3.0', 0.5))}). "
      f"There the realized rate would add {vs(CH, 'rule_oracle_daily', '1.5', 0.5)[0]:.1f}% and {vs(CH, 'rule_oracle_daily', '3.0', 0.5)[0]:.1f}%, so better show-up forecasts have most to offer where capacity is tight.")
    H2("3.6 Query interface")
    slow = {k: v for k, v in lat.items() if v["cold_s"] > 0.5}
    P(f"The pipeline can be queried in English or Turkish through an agent that calls tools {cite('react', 'toolformer')} (Fig. 4). Five read-only tools return every figure; a deterministic keyword router selects the tool, validates its arguments and logs the call. "
      f"On {rt['n']} questions written by an AI assistant that had seen the router's keywords, {rt['correct']['k']} were routed correctly ({100 * rt['correct']['rate']:.1f}%, 95% Wilson interval {100 * rt['correct']['wilson95'][0]:.1f} to {100 * rt['correct']['wilson95'][1]:.1f}); "
      f"in the {rt['safe_miss']['k']} misses no wrong tool was run. Of {sum(v['total'] for v in sf['results'].values())} out-of-scope, invalid or injection prompts, {sum(v['passed'] for v in sf['results'].values())} were handled as intended, and the exception ran a read-only tool. "
      f"The first call takes up to {max(v['cold_s'] for v in slow.values()):.0f} s and cached calls under {max(1, int(max(v['warm_disk_s'] for v in slow.values())) + 1)} s. An optional language-model backend exists but was not evaluated, and no user study was run, so we make no claim about usability.")
    figure(doc, "r3_architecture.png", "Figure 4: Query interface. Every number in an answer comes from a tool.", width=11)

    H1("4. Discussion")
    H2("4.1 Hedging a risk that is not there")
    P("The MILP solved its problem correctly. The problem was wrong: it treated the show-up rate as independent of demand. The usual argument for simple rules is estimation error. Here the cause is different, a dependence that the scenario generator discarded, and the remedy is cheap, because using past days as they occurred needs no extra data and no forecast. "
      "Part of the negative correlation may be mechanical, since cancelled bookings raise gross demand and lower the show-up rate at the same time. For the limit this does not matter, because what counts is whether many arrivals and many bookings coincide.")
    H2("4.2 Implications for hotels")
    P("If a hotel uses the simple rule, computing the show-up rate over the last four weeks instead of the whole history is the easiest improvement we found. If it uses an optimization model, demand and cancellations should be drawn from the same past days. "
      "A better demand forecast does not improve a single-class overbooking limit while the two are treated as independent; it may still be valuable for pricing and staffing, which we did not study.")
    H2("4.3 Implications for benchmarks")
    P("Public booking data rarely include capacity, and a high percentile of realized occupancy is a natural substitute. Our results show that this choice can remove most of the walking risk and make generous policies look excellent. Studies of overbooking on such data should report an accept-everything baseline and several capacities.")
    H2("4.4 Limitations")
    bullets(doc, [
        "Capacity, walk cost and a constant room price are assumptions. Results are relative comparisons, not revenue predictions for a hotel.",
        "Two hotels in one country, about two years, ending in 2017. A second dataset is needed before generalizing.",
        "The limit applies to all bookings ever made for a day. Real systems adjust it as bookings and cancellations arrive, and rooms cancelled early can be resold; both reduce the value of a static limit.",
        "Observed bookings are not full demand, because refused requests are not recorded.",
        "The paired and equal-information analyses are exploratory. They should be confirmed on other data with hypotheses fixed in advance.",
        "One draw of 40 scenarios per window adds noise: over 20 redraws the MILP's difference from the rule had a standard deviation of "
        f"{W(RH)['redraw40_vs_rule']['sd']:.1f} (resort) and {W(CH)['redraw40_vs_rule']['sd']:.1f} (city) percentage points, and it was negative in every redraw. Table 4, Table 5 and Fig. 3 use 2,000 scenarios for the MILP with independent draws.",
        "The literature was selected, not systematically reviewed."])

    H1("5. Conclusions")
    P("On two years of real bookings, a scenario-based MILP that draws demand and show-ups independently earned less than dividing capacity by the average show-up rate, unless walking a guest cost well below one room price. Its formulation is sound, but it hedges against a coincidence of high demand and high show-up rates that hardly occurs in the data. "
      "Keeping past days as pairs removed the loss at every capacity we tested. Updating the average show-up rate improved the simple rule at the default capacity. For practice and for research, the description of show-up uncertainty mattered more than the choice between a rule and an optimizer.")

    H1("CRediT authorship contribution statement")
    P("Süeda Yurdakonar: Conceptualization, Investigation, Writing – review & editing. Emre Atay Tümer: Conceptualization, Methodology, Software, Formal analysis, Data curation, Visualization, Writing – original draft.")
    H1("Ethics statement")
    P(f"This study used only a publicly available, anonymised hotel booking dataset released by its original authors {cite('antonio19')}. No data were collected from human participants.")
    H1("Declaration of competing interest")
    P("The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.")
    H1("Funding")
    P("This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.")
    H1("Data availability")
    P(f"The dataset is available from the original publication {cite('antonio19')}. Code, tests, results, preregistration files and question sets are available at https://github.com/Atytmr07/hotel-demand-agent.")
    H1("Declaration of generative AI and AI-assisted technologies in the manuscript preparation process")
    P("During the preparation of this work the authors used Claude (Anthropic) to write and test code, to design and run analyses, to draft and edit the text, and to write evaluation questions. After using this tool, the authors reviewed "
      "and edited the content as needed and take full responsibility for the content of the published article.")
    assert set(order) == set(REFS), set(REFS) ^ set(order)
    H1("References")
    for i, k in enumerate(order, 1):
        P(f"[{i}] {REFS[k]}", size=10, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=3)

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
