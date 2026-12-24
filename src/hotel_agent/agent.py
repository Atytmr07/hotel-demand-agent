"""Hotel revenue agent: answers questions by calling validated tools; every number comes from a tool.

Backends
- "rules": deterministic bilingual (Turkish/English) router, zero cost, always available.
- "gemini": Gemini function calling over the same tools; used only when GEMINI_API_KEY is set. Falls back to "rules" on any error.
Every call is appended to logs/agent_calls.jsonl (audit trail). Run: python -m hotel_agent.agent "question"
"""
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from hotel_agent import tools as T

LOG = Path(__file__).resolve().parents[2] / "logs" / "agent_calls.jsonl"
GEMINI_MODEL = os.environ.get("HOTEL_AGENT_MODEL", "gemini-2.5-flash")
SYSTEM = (
    "You are a hotel revenue assistant. Answer only with numbers returned by the tools; never invent figures. "
    "Always mention the key assumptions (capacity, walk cost) when giving recommendations. If a question is outside "
    "forecasting, overbooking limits, policy comparison or sensitivity for the Resort or City hotel, say so. "
    "Reply in the language of the question."
)

_TR = str.maketrans({"ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c"})
MONTHS = ["ocak", "subat", "mart", "nisan", "mayis", "haziran", "temmuz", "agustos", "eylul", "ekim", "kasim", "aralik",
          "january", "february", "april", "june", "july", "august", "september", "october", "november", "december"]

INTENTS = [  # priority order
    ("sensitivity_table", ["sensitiv", "duyarl", "walk maliyeti degis", "walk cost chang", "walk maliyetine"]),
    ("compare_policies", ["compare", "karsilastir", "backtest", "baseline", "policy", "politika", "revenue", "gelir", "kazanc", "better than", "daha iyi", "kural"]),
    ("recommend_limits", ["overbook", "limit", "recommend", "oner", "kac rezervasyon", "kabul", "accept", "how many booking", "how many reservation"]),
    ("get_forecast", ["forecast", "tahmin", "demand", "talep", "doluluk", "occupancy", "how full", "dolu"]),
    ("explain_assumptions", ["assumption", "varsayim", "capacity", "kapasite", "why", "neden", "limitation", "sinirlama", "guven", "trust", "reliable", "nasil hesap"]),
]


def normalize(q: str) -> str:
    return q.replace("İ", "i").replace("I", "i").lower().translate(_TR)


def detect_lang(q: str) -> str:
    n = normalize(q)
    tr_chars = any(c in q for c in "ışğüöçİ")
    tr_words = re.search(r"\b(ne|icin|nasil|kac|otel|olursa|oner\w*|tahmin\w*|karsilastir\w*|gelir\w*|varsayim\w*|bana|goster|mi|mu)\b", n)
    return "tr" if (tr_chars or tr_words) else "en"


def detect_hotels(n: str) -> list[str]:
    if re.search(r"\b(both|her iki|ikisi|iki otel|each hotel)\b", n):
        return ["resort", "city"]
    found = []
    if "resort" in n:
        found.append("resort")
    if re.search(r"\bcity\b|\bsehir\b", n):
        found.append("city")
    return found


def detect_walk(n: str) -> float | None:
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:x|kat\b|times)", n) or re.search(r"walk[^0-9]{0,25}(\d+(?:[.,]\d+)?)", n)
    return float(m.group(1).replace(",", ".")) if m else None


def route(question: str) -> dict:
    """Return {"intent", "hotels", "walk", "lang", "month_note"}; intent is a tool name, 'needs_hotel' or 'out_of_scope'."""
    n = normalize(question)
    intent = next((name for name, kws in INTENTS if any(k in n for k in kws)), None)
    hotels = detect_hotels(n)
    out = {"lang": detect_lang(question), "hotels": hotels, "walk": detect_walk(n),
           "month_note": any(re.search(rf"\b{m}\w*", n) for m in MONTHS)}
    if intent is None:
        out["intent"] = "out_of_scope"
    elif intent != "explain_assumptions" and not hotels:
        out["intent"] = "needs_hotel"
        out["pending"] = intent
    else:
        out["intent"] = intent
    return out


# ------------------------------------------------------------------ answer templates
ASSUMPTIONS_TR = [  # same order as tools.explain_assumptions
    "Veri setinde otel kapasitesi yok; kapasite, günlük net doluluğun 90. yüzdeliği olarak varsayıldı.",
    "Walk maliyeti (yer bulunamayan misafiri başka otele göndermenin maliyeti) ortalama oda fiyatının katı olarak varsayıldı, varsayılan 1,5.",
    "Talebin kapasiteden bağımsız gözlendiği varsayıldı.",
    "Verideki iptal oranı yaklaşık %40; bu yüzden gelir artışları büyük ve gerçek bir otel için mutlak değer değil.",
    "Tahminler verinin son gününden (2017-08-31) sonraki 28 günü kapsar, istenen bir ayı değil.",
    "Yalnızca iki otel ve yaklaşık iki yıllık veri kullanıldı; sonuçlar genellenemez.",
]


def _fmt(intent: str, r: dict, lang: str) -> str:
    tr = lang == "tr"
    h = r.get("hotel", "")
    if intent == "get_forecast":
        return (
            f"{h}: {r['period'][0]} - {r['period'][1]} için tahmin edilen ortalama doluluk {r['mean_rooms']} oda/gün, en yüksek {r['peak_rooms']} oda ({r['peak_date']}). "
            f"Model: {r['model']} (doğrulama MAPE %{r['validation_mape_pct']})." if tr else
            f"{h}: for {r['period'][0]} to {r['period'][1]} the forecast mean occupancy is {r['mean_rooms']} rooms/day, peaking at {r['peak_rooms']} ({r['peak_date']}). "
            f"Model: {r['model']} (validation MAPE {r['validation_mape_pct']}%)."
        )
    if intent == "recommend_limits":
        return (
            f"{h}: {r['period'][0]} - {r['period'][1]} için önerilen rezervasyon limiti ortalama {r['mean_limit']} oda (varsayılan kapasite {r['capacity_assumed']}); "
            f"{r['days_overbooked']} günde overbooking öneriliyor, en yüksek limit {r['max_limit']}. İlk 7 gün: {r['first_7_limits']}. "
            f"Varsayımlar: kapasite {r['capacity_assumed']}, walk maliyeti {r['walk_multiplier']} x oda fiyatı ({r['walk_cost_usd']}, veri setinin para biriminde). "
            f"Karşılaştırma için: eşleşmiş senaryolu MILP {r['paired_milp_limit']}, son 28 günün gelme oranı kuralı {r['rule_last_28_days_limit']}. Uyarı: 336 günlük testimizde bu MILP, walk maliyeti 1,5 ve üzerindeyken basit kuraldan az kazandırdı." if tr else
            f"{h}: for {r['period'][0]} to {r['period'][1]} the recommended booking limit averages {r['mean_limit']} rooms (assumed capacity {r['capacity_assumed']}); "
            f"overbooking is advised on {r['days_overbooked']} days, with a maximum limit of {r['max_limit']}. First 7 days: {r['first_7_limits']}. "
            f"Assumptions: capacity {r['capacity_assumed']}, walk cost {r['walk_multiplier']} x room price ({r['walk_cost_usd']} in the currency of the data). "
            f"For comparison: paired-scenario MILP {r['paired_milp_limit']}, show-rate rule on the last 28 days {r['rule_last_28_days_limit']}. Caution: in our 336-day test this MILP earned less than the simple rule at walk costs of 1.5 or more."
        )
    if intent == "compare_policies":
        p, w = r["revenue_vs_no_overbooking_pct"], r["guests_walked"]
        return (
            f"{h}, son 112 gün geriye dönük test (walk maliyeti {r['walk_multiplier']} x): overbooking'siz politikaya göre gelir değişimi: MILP %{p['optimized']}, "
            f"gelme oranı kuralı %{p['rule_show_rate']}, sabit %10 %{p['rule_10pct']}. MILP, kurala göre %{r['milp_vs_show_rate_rule_pct']}. "
            f"Yürütülen misafir: MILP {w['optimized']}, kural {w['rule_show_rate']}." if tr else
            f"{h}, last-112-day backtest (walk cost {r['walk_multiplier']} x): revenue vs. no overbooking: MILP {p['optimized']}%, "
            f"show-rate rule {p['rule_show_rate']}%, fixed 10% {p['rule_10pct']}%. The MILP is {r['milp_vs_show_rate_rule_pct']}% vs. the rule. "
            f"Guests walked: MILP {w['optimized']}, rule {w['rule_show_rate']}."
        )
    if intent == "sensitivity_table":
        s = ", ".join(f"{k}x: {v:+}%" for k, v in r["milp_vs_rule_pct_by_walk_multiplier"].items())
        return (f"{h}: MILP gelirinin gelme oranı kuralına göre farkı, walk maliyetine göre: {s}. MILP yalnızca düşük walk maliyetinde üstün." if tr else
                f"{h}: MILP revenue vs. the show-rate rule by walk cost: {s}. The MILP wins only when the walk cost is low.")
    if intent == "explain_assumptions":
        head = "Varsayımlar ve sınırlar:" if tr else "Assumptions and limitations:"
        return head + "\n" + "\n".join(f"- {a}" for a in (ASSUMPTIONS_TR if tr else r["assumptions"]))
    return str(r)


HELP = {
    "en": "I could not match your question to anything I can answer. I handle the Resort or City hotel: occupancy forecast, recommended overbooking limits, "
          "a revenue comparison of policies, sensitivity to the walk cost, and the model's assumptions. Try rephrasing with one of those topics.",
    "tr": "Sorunuzu yanıtlayabildiğim bir konuyla eşleştiremedim. Resort veya City otel için doluluk tahmini, önerilen overbooking limitleri, politika gelir "
          "karşılaştırması, walk maliyeti duyarlılığı ve model varsayımları hakkında soru yanıtlayabilirim. Sorunuzu bu konulardan biriyle yeniden ifade edin.",
}
ASK_HOTEL = {"en": "Which hotel do you mean: Resort or City?", "tr": "Hangi otel için: Resort mu City mi?"}
MONTH_NOTE = {
    "en": "Note: forecasts cover the 28 days after the last day in the data (2017-08-31), not a chosen month.",
    "tr": "Not: tahminler verinin son gününden (2017-08-31) sonraki 28 günü kapsar, seçilen bir ayı değil.",
}


def _log(entry: dict) -> None:
    try:
        LOG.parent.mkdir(exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass  # logging must never break an answer


class Agent:
    def __init__(self, backend: str = "auto", log: bool = True):
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.backend = "gemini" if (backend == "gemini" or (backend == "auto" and key)) else "rules"
        self.log = log

    # ---- rules backend
    def _ask_rules(self, question: str) -> tuple[str, list]:
        r = route(question)
        lang = r["lang"]
        if r["intent"] == "out_of_scope":
            return HELP[lang], []
        if r["intent"] == "needs_hotel":
            return ASK_HOTEL[lang], []
        calls, parts = [], []
        for hotel in (r["hotels"] or [None]):
            args = {} if r["intent"] == "explain_assumptions" else {"hotel": hotel}
            if r["walk"] is not None and r["intent"] in ("recommend_limits", "compare_policies"):
                args["walk_multiplier"] = r["walk"]
            t0 = time.time()
            try:
                res = T.TOOLS[r["intent"]](**args)
                parts.append(_fmt(r["intent"], res, lang))
                calls.append({"tool": r["intent"], "args": args, "seconds": round(time.time() - t0, 2)})
            except (T.ToolInputError, FileNotFoundError) as e:
                parts.append(f"{'Hata' if lang == 'tr' else 'Error'}: {e}")
                calls.append({"tool": r["intent"], "args": args, "error": str(e)})
        if r["month_note"] and r["intent"] in ("get_forecast", "recommend_limits"):
            parts.append(MONTH_NOTE[lang])
        return "\n".join(parts), calls

    # ---- gemini backend (needs a key; untested without one)
    def _ask_gemini(self, question: str) -> tuple[str, list]:
        from google import genai
        from google.genai import types

        client = genai.Client()
        cfg = types.GenerateContentConfig(system_instruction=SYSTEM, tools=list(T.TOOLS.values()), temperature=0)
        resp = client.models.generate_content(model=GEMINI_MODEL, contents=question, config=cfg)
        history = getattr(resp, "automatic_function_calling_history", None) or []
        calls = []
        for turn in history:
            for part in getattr(turn, "parts", None) or []:
                fc = getattr(part, "function_call", None)
                if fc:
                    calls.append({"tool": fc.name, "args": dict(fc.args or {})})
        if not resp.text:
            raise RuntimeError("empty Gemini response")
        return resp.text, calls

    def ask(self, question: str) -> dict:
        t0, backend, error = time.time(), self.backend, None
        if backend == "gemini":
            try:
                answer, calls = self._ask_gemini(question)
            except Exception as e:  # any API/network/tool error -> deterministic fallback
                error, backend = f"{type(e).__name__}: {e}", "rules(fallback)"
                answer, calls = self._ask_rules(question)
        else:
            answer, calls = self._ask_rules(question)
        out = {"answer": answer, "backend": backend, "tool_calls": calls, "seconds": round(time.time() - t0, 2)}
        if error:
            out["backend_error"] = error
        if self.log:
            _log({"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "question": question, **out})
        return out


def main(argv: list[str]) -> None:
    agent = Agent()
    print(f"[backend: {agent.backend}] type a question, or 'q' to quit")
    if argv:
        print(agent.ask(" ".join(argv))["answer"])
        return
    while True:
        try:
            q = input("> ").strip()
        except EOFError:
            break
        if q.lower() in {"q", "quit", "exit", ""}:
            break
        print(agent.ask(q)["answer"], "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
