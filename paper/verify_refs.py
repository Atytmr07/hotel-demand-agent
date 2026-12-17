"""Query Crossref for each reference candidate and print the best matches, so the DOI/title/year can be checked by a human.
No personal data is sent: only the bibliographic query string."""
import json, sys, urllib.parse, urllib.request

QUERIES = {
 "Rothstein1985": "Rothstein OR and the airline overbooking problem Operations Research 1985",
 "Subramanian1999": "Subramanian Stidham Lautenbacher Airline yield management with overbooking, cancellations, and no-shows",
 "Antonio2019": "Antonio de Almeida Nunes Hotel booking demand datasets Data in Brief",
 "Antonio2017": "Antonio de Almeida Nunes Predicting hotel booking cancellation to decrease uncertainty and increase revenue",
 "Breiman2001": "Breiman Random forests Machine Learning 2001",
 "ChenGuestrin2016": "Chen Guestrin XGBoost: A scalable tree boosting system",
 "Talluri2004": "Talluri van Ryzin The Theory and Practice of Revenue Management",
 "ReAct": "ReAct: Synergizing Reasoning and Acting in Language Models",
 "Toolformer": "Toolformer: Language Models Can Teach Themselves to Use Tools",
 "WeatherfordKimes2003": "Weatherford Kimes A comparison of forecasting methods for hotel revenue management",
 "WeatherfordBodily1992": "Weatherford Bodily A taxonomy and research overview of perishable-asset revenue management",
 "Morales2010": "Morales Wang Forecasting cancellation rates for services booking revenue management using data mining",
 "Falk2018": "Falk Vieru Modelling the cancellation behaviour of hotel guests",
 "Karaesmen2004": "Karaesmen van Ryzin Overbooking with substitutable inventory classes",
 "Hadjinicola1997": "Hadjinicola Panayi The overbooking problem in hotels with multiple tour-operators",
 "Sierag2015": "Sierag Koole van der Mei van der Rest Zwart Revenue management under customer choice behaviour with cancellations and overbooking",
 "Koide2005": "Koide Ishii The hotel yield management with two types of room reservations",
 "Chen2011cancel": "Chen Schwartz Vargas The search for the best cancellation policy hotel",
 "Ivanov2006": "Ivanov Overbooking hotel revenue management",
 "Liu2019hotel": "Liu Sun Zhang hotel cancellation prediction machine learning bookings",
}
only = sys.argv[1:] or QUERIES
for k in only:
    q = urllib.parse.urlencode({"query.bibliographic": QUERIES[k], "rows": 3, "select": "DOI,title,author,issued,container-title"})
    try:
        d = json.load(urllib.request.urlopen("https://api.crossref.org/works?" + q, timeout=30))
    except Exception as e:
        print(k, "ERROR", e); continue
    print("==", k)
    for it in d["message"]["items"]:
        au = ", ".join(a.get("family", "?") for a in it.get("author", [])[:3])
        print("  ", it["DOI"], "|", (it.get("title") or ["?"])[0][:90], "|", au, "|", it.get("issued", {}).get("date-parts", [[None]])[0][0], "|", (it.get("container-title") or [""])[0][:40])
