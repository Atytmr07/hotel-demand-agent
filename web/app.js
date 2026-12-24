import { outcome, suggest, quickLimit, parseNights } from "./model.js";
import { TEXT } from "./text.js";

const KEY = "fullhouse.v1", MIN_NIGHTS = 28, SHOWN = 90, DAY = 864e5;
const $ = (s) => document.querySelector(s);

/* ---- small helpers ---- */
function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "style") e.style.cssText = v;
    else if (k in e && !k.startsWith("aria") && k !== "list") e[k] = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...kids.flat().filter((x) => x != null && x !== false));
  return e;
}
const S = (tag, a) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const k in a) e.setAttribute(k, a[k]); return e; };
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const shift = (n) => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + n); return iso(d); };
const local = (s) => new Date(s + "T12:00:00");
const isWhole = (v) => /^\d{1,5}$/.test(String(v).trim());

/* ---- state, kept on this device only ---- */
let state = { active: "resort", hotels: {} }, SAMPLES = null, EVIDENCE = null, canAsk = false, storageOK = true;
try { state = { ...state, ...JSON.parse(localStorage.getItem(KEY) || "{}") }; } catch { /* unreadable: start fresh */ }
state.lang ||= (navigator.language || "en").startsWith("tr") ? "tr" : "en";
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { if (storageOK) { storageOK = false; toast(t("storage_err")); } } };

const t = (k, v = {}) => { const s = TEXT[state.lang][k]; return typeof s === "string" ? s.replace(/\{(\w)\}/g, (_, x) => v[x] ?? "") : s; };
const num = (x, d = 0) => new Intl.NumberFormat(state.lang, { maximumFractionDigits: d, minimumFractionDigits: 0 }).format(x);
const pct = (x) => new Intl.NumberFormat(state.lang, { style: "percent", maximumFractionDigits: Math.abs(x) < 0.1 ? 1 : 0, signDisplay: "exceptZero" }).format(x);
const day = (s, o = { day: "numeric", month: "short", year: "numeric" }) => new Intl.DateTimeFormat(state.lang, o).format(local(s));
let toastTimer;
function toast(msg) { const e = $("#toast"); e.textContent = msg; e.classList.add("on"); clearTimeout(toastTimer); toastTimer = setTimeout(() => e.classList.remove("on"), 4000); }

const settings = () => (state.hotels[state.active] ||= { ...sampleSettings(state.active), nights: {}, extra: [] });
function sampleSettings(k) { const s = SAMPLES[k]; return { rooms: s.rooms, price: s.price, walk: Math.round(s.price * 1.5), cur: "€" }; }
const cache = new Map();
function sampleHistory(k) {
  if (!cache.has(k)) {
    const s = SAMPLES[k], t0 = Date.parse(s.start + "T00:00:00Z");
    cache.set(k, s.bookings.map((b, i) => [new Date(t0 + i * DAY).toISOString().slice(0, 10), b, s.arrivals[i]]));
  }
  return cache.get(k);
}
function history() {
  const all = new Map((SAMPLES[state.active] ? sampleHistory(state.active) : []).map((r) => [r[0], r]));
  for (const r of settings().extra) all.set(r[0], r);
  return [...all.values()].sort((a, b) => (a[0] < b[0] ? -1 : 1));
}
/* everything the pages need to know about the current hotel */
function plan() {
  const s = settings(), H = history(), ratio = s.walk / s.price, quick = H.length < MIN_NIGHTS;
  let g;
  if (quick) { const q = quickLimit(s.rooms, (s.show || 80) / 100); g = { best: q, careful: q, top: q }; }
  else g = suggest(H, s.rooms, ratio);
  const c = s.choice, limit = typeof c === "number" ? Math.max(s.rooms, Math.min(c, g.top)) : c === "careful" ? g.careful : g.best;
  return { s, H, ratio, quick, ...g, limit };
}

/* ---- frame ---- */
const TABS = ["plan", "nights", "data", "proof"];
const tab = () => (TABS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "plan");
function frame() {
  document.documentElement.lang = state.lang;
  if (state.theme) document.documentElement.dataset.theme = state.theme;
  $("#skip").textContent = t("skip");
  $("#tabs").replaceChildren(...TABS.map((k) => h("a", { href: "#" + k, "aria-current": tab() === k ? "page" : null }, t("tab_" + k))));
  const opts = ["resort", "city", ...(state.hotels.mine ? ["mine"] : [])];
  $("#tools").replaceChildren(
    h("select", { "aria-label": t("hotel_pick"), onchange: (e) => { state.active = e.target.value; save(); render(); } },
      opts.map((k) => h("option", { value: k, selected: k === state.active }, t("hotel_" + k)))),
    h("button", { className: "btn quiet", lang: state.lang === "en" ? "tr" : "en", onclick: () => { state.lang = state.lang === "en" ? "tr" : "en"; save(); render(); } }, h("span", { className: "long" }, t("lang")), h("span", { className: "short", "aria-hidden": "true" }, state.lang === "en" ? "TR" : "EN")),
    h("button", { className: "btn quiet", "aria-label": t("theme"), title: t("theme"), onclick: () => {
      const dark = state.theme ? state.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
      state.theme = dark ? "light" : "dark"; save(); frame();
    } }, "◐"));
  $("#notice").replaceChildren(...(state.hotels.mine ? [] : [h("div", {}, t("sample_note"), h("button", { className: "btn", onclick: setup }, t("setup")))]));
}
function render(focus) {
  frame();
  $("#main").replaceChildren(...{ plan: planPage, nights: nightsPage, data: dataPage, proof: proofPage }[tab()]());
  document.title = `${t("tab_" + tab())} – Fullhouse`;
  if (focus) { $("#main").focus({ preventScroll: true }); scrollTo(0, 0); }
}

/* ---- limit page ---- */
let page = 0, picked = null;
function sentence(refresh) {
  const s = settings();
  const f = (k, label, min, max, pre) => {
    const i = h("input", { type: "text", inputMode: "numeric", value: s[k], "aria-label": label, title: label, style: `--w:${String(s[k]).length}` });
    i.addEventListener("input", () => {
      const v = Number(i.value), ok = isWhole(i.value) && v >= min && v <= max;
      i.style.setProperty("--w", Math.max(2, i.value.length));
      i.setAttribute("aria-invalid", !ok);
      if (ok) { s[k] = v; if (k === "rooms") s.choice = null; save(); refresh(); }
    });
    i.addEventListener("blur", () => { if (i.getAttribute("aria-invalid") === "true") { i.value = s[k]; i.setAttribute("aria-invalid", false); toast(t("range_err", { a: min, b: num(max) })); } });
    return h("span", { className: "f" }, pre || "", i);
  };
  return h("p", { className: "sentence" }, t("s1"), " ", f("rooms", t("f_rooms"), 1, 2000), " ", t("s2"), " ", f("price", t("f_price"), 1, 99999, s.cur), state.lang === "tr" ? ". " : " ", t("s3"), " ", f("walk", t("f_walk"), 0, 99999, s.cur), " ", t("s4"));
}
function planPage() {
  const answer = h("div", { className: "answer" }), body = h("div", { className: "stack", style: "gap:40px" });
  page = 0; picked = null;
  const refresh = () => {
    const p = plan(), showRate = p.quick ? (p.s.show || 80) : (100 * p.H.reduce((a, r) => a + r[2], 0)) / Math.max(1, p.H.reduce((a, r) => a + r[1], 0));
    const title = h("h1", {});
    const setTitle = (L) => { const [a, z] = TEXT[state.lang][L > p.s.rooms ? "head" : "head_same"].split("{n}"); title.replaceChildren(a, h("b", {}, num(L)), z); };
    setTitle(p.limit);
    answer.replaceChildren(title, h("p", { className: "lead" }, p.quick ? t("why_quick", { s: num(showRate) }) : t("why", { s: num(showRate), r: num(p.s.rooms), e: num(outcome(p.s.rooms, p.H, p.s.rooms, p.ratio).empty) })));
    body.replaceChildren(...(p.quick ? [h("div", { className: "row" }, h("a", { className: "btn main", href: "#data" }, t("add_nights")))] : [slider(p, setTitle), past(p)]));
  };
  refresh();
  return [h("section", {}, answer, sentence(refresh), h("p", { className: "small soft" }, t("walk_help"))), body];
}
let redrawPast = () => {};
function slider(p, setTitle) {
  const { s, H, ratio } = p, max = Math.max(p.top, s.rooms + 1);
  const out = h("output", {}), facts = h("dl", { className: "facts" });
  const r = h("input", { type: "range", min: s.rooms, max, value: p.limit, id: "limit" });
  const pre = [["best", p.best], ["careful", p.careful]].filter(([k, n]) => k === "best" || n < p.best)
    .map(([k, n]) => h("button", { className: "btn", type: "button", onclick: () => { r.value = n; s.choice = k; save(); draw(); } }, t("use_" + k, { n: num(n) })));
  const fact = (v, k, cls, vars) => h("div", { className: cls || "" }, h("dt", {}, t(k, vars)), h("dd", {}, v));
  function draw() {
    const L = +r.value, o = outcome(L, H, s.rooms, ratio);
    r.style.setProperty("--p", `${(100 * (L - s.rooms)) / (max - s.rooms)}%`);
    out.textContent = num(L);
    pre.forEach((b, i) => b.setAttribute("aria-pressed", L === [p.best, p.careful][i]));
    const small = (x) => num(x, x < 10 ? 1 : 0);
    facts.replaceChildren(fact(pct(o.base > 0 ? o.income / o.base - 1 : 0), "o_income", "", { r: num(s.rooms) }), fact(small(100 * o.away), "o_away", "risk"), fact(small(100 * o.awayNights), "o_nights"), fact(small(o.empty), "o_empty"));
    setTitle(L);
    redrawPast(L);
  }
  r.addEventListener("input", () => { s.choice = +r.value; save(); draw(); });
  requestAnimationFrame(draw); draw();
  return h("div", { className: "panel" },
    h("div", { className: "slide" }, h("div", { className: "now" }, h("label", { htmlFor: "limit" }, t("slider")), out), r,
      h("div", { className: "ends small soft" }, h("span", {}, t("rooms_line", { n: num(s.rooms) })), h("span", {}, num(max)))),
    h("div", { className: "stack" }, h("div", { className: "row" }, pre), pre.length > 1 && h("p", { className: "small soft" }, t("careful_note")), p.best === p.top && p.top > s.rooms && h("p", { className: "small soft" }, t("top_note", { t: num(p.top) }))),
    facts);
}
function past(p) {
  const { s, H } = p, sub = h("p", { className: "soft" }), box = h("div", { className: "chart" }), board = h("div", { className: "board", "aria-hidden": "true" }), line = h("p", { className: "night", "aria-live": "polite" });
  const older = h("button", { className: "btn", onclick: () => { page++; picked = null; draw(); } }, "← ", t("earlier")), newer = h("button", { className: "btn", onclick: () => { page--; picked = null; draw(); } }, t("later"), " →");
  let L = p.limit;
  const turned = (r) => (r[1] ? (Math.min(L, r[1]) * r[2]) / r[1] : 0);
  function draw() {
    const end = H.length - page * SHOWN, rows = H.slice(Math.max(0, end - SHOWN), end), v = rows.map(turned);
    if (picked == null || picked >= rows.length) picked = v.indexOf(Math.max(...v));
    older.disabled = end - SHOWN <= 0; newer.disabled = page === 0;
    sub.textContent = t("past_sub", { n: num(L) });
    const W = 640, B = 222, topY = 22, bw = W / rows.length, hi = Math.max(s.rooms * 1.12, ...v), y = (x) => B - ((B - topY) * x) / hi;
    const g = S("svg", { viewBox: `0 0 ${W} 250`, preserveAspectRatio: "none", role: "slider", tabindex: 0, "aria-label": t("chart_label"), "aria-valuemin": 1, "aria-valuemax": rows.length, "aria-valuenow": picked + 1, "aria-valuetext": day(rows[picked][0]) });
    g.append(S("rect", { class: "sel", x: picked * bw, y: 0, width: bw, height: B }));
    v.forEach((x, i) => {
      const w = Math.min(24, bw - Math.min(2, bw * 0.3)), X = i * bw + (bw - w) / 2, u = Math.min(x, s.rooms);
      g.append(S("rect", { class: "u", x: X, y: y(u), width: w, height: Math.max(0, B - y(u)) }));
      if (x > s.rooms) g.append(S("rect", { class: "o", x: X, y: y(x), width: w, height: Math.max(1.5, y(s.rooms) - y(x) - 2) }));
    });
    g.append(S("line", { class: "cap", x1: 0, x2: W, y1: y(s.rooms), y2: y(s.rooms), "vector-effect": "non-scaling-stroke" }), S("line", { class: "base", x1: 0, x2: W, y1: B, y2: B, "vector-effect": "non-scaling-stroke" }));
    const pick = (i) => { picked = Math.max(0, Math.min(rows.length - 1, i)); g.setAttribute("aria-valuenow", picked + 1); g.setAttribute("aria-valuetext", day(rows[picked][0])); g.querySelector(".sel").setAttribute("x", picked * bw); showNight(rows[picked]); };
    const at = (e) => { const b = g.getBoundingClientRect(); pick(Math.floor(((e.clientX - b.left) / b.width) * rows.length)); };
    g.addEventListener("pointermove", (e) => (e.pointerType === "mouse" || e.buttons) && at(e)); g.addEventListener("click", at);
    g.addEventListener("keydown", (e) => { const m = { ArrowLeft: picked - 1, ArrowRight: picked + 1, Home: 0, End: rows.length - 1 }[e.key]; if (m != null) { e.preventDefault(); pick(m); } });
    const had = box.contains(document.activeElement);
    box.replaceChildren(h("div", { className: "small soft" }, "┄ ", t("rooms_line", { n: num(s.rooms) })), g, h("div", { className: "ends small soft" }, h("span", {}, day(rows[0][0])), h("span", {}, day(rows.at(-1)[0]))));
    if (had) g.focus();
    showNight(rows[picked]);
  }
  function showNight(r) {
    const x = Math.round(turned(r)), used = Math.min(x, s.rooms), over = Math.max(0, x - s.rooms), unit = Math.max(1, Math.ceil((s.rooms + over) / 600));
    const cells = (n, c) => Array.from({ length: Math.round(n / unit) }, () => h("i", { className: c }));
    board.style.setProperty("--c", s.rooms > 300 ? "11px" : s.rooms > 120 ? "16px" : s.rooms > 50 ? "22px" : "30px");
    board.replaceChildren(...cells(used, ""), ...cells(s.rooms - used, "e"), ...cells(over, "a"));
    line.textContent = `${t("night_line", { d: day(r[0]), b: num(r[1]), k: num(Math.min(L, r[1])), s: num(x) })} ${over ? t("night_away", { n: num(over) }) : x === s.rooms ? t("night_full") : t("night_empty", { n: num(s.rooms - x) })}`;
  }
  redrawPast = (n) => { L = n; draw(); };
  draw();
  const key = h("ul", { className: "key" }, [["", "k_used"], ["e", "k_empty"], ["a", "k_away"]].map(([c, k]) => h("li", {}, h("i", { className: c }), t(k))));
  return h("section", {}, h("div", { className: "stack", style: "gap:4px" }, h("h2", {}, t("past")), sub), key,
    h("div", { className: "past" }, h("div", { className: "stack" }, box, h("div", { className: "row" }, older, newer)), h("div", { className: "stack" }, line, board)));
}

/* ---- nights page ---- */
function nightState(b, L) {
  if (b == null) return ["none", t("st_none", { n: num(L) })];
  const left = L - b;
  if (left < 0) return ["over", t("st_over", { n: num(-left) })];
  if (left === 0) return ["full", t("st_full")];
  return left <= Math.max(3, L * 0.03) ? ["last", t("st_last", { n: num(left) })] : ["left", t("st_left", { n: num(left) })];
}
function nightsPage() {
  const p = plan(), { s, limit: L } = p, today = shift(0);
  function cell(d, big) {
    const id = "n" + d, status = h(big ? "p" : "div", { className: "status" }), bar = h("i"), inp = h("input", { id, type: "text", inputMode: "numeric", value: s.nights[d] ?? "", autocomplete: "off" });
    const meter = h("div", { className: "meter", "aria-hidden": "true" }, bar);
    const box = big
      ? h("section", { className: "tonight" }, h("div", {}, h("p", { className: "soft" }, `${t("tonight")}, ${day(d, { weekday: "long", day: "numeric", month: "long" })}`), status, meter), h("div", { className: "stack", style: "gap:4px" }, h("label", { htmlFor: id }, t("bookings")), inp))
      : h("li", {}, h("label", { htmlFor: id }, day(d, { weekday: "short" }), h("span", {}, day(d, { day: "numeric", month: "short" }))), inp, status, meter);
    const draw = () => { const b = s.nights[d], [k, txt] = nightState(b, L); box.dataset.s = k; status.textContent = txt; bar.style.width = `${Math.min(100, (100 * (b || 0)) / L)}%`; };
    inp.addEventListener("input", () => {
      const v = inp.value.trim(), ok = v === "" || isWhole(v);
      inp.setAttribute("aria-invalid", !ok);
      if (!ok) { status.textContent = t("num_err"); return; }
      if (v === "") delete s.nights[d]; else s.nights[d] = +v;
      save(); draw();
    });
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") { const a = [...document.querySelectorAll(".tonight input, .weeks input")]; a[a.indexOf(inp) + 1]?.focus(); } });
    draw();
    return box;
  }
  const lead = (local(shift(1)).getDay() + 6) % 7; // weeks start on Monday
  const open = Object.keys(s.nights).filter((d) => d < today).sort();
  const closing = open.length && h("section", {}, h("div", { className: "stack", style: "gap:4px" }, h("h2", {}, t("close_h")), h("p", { className: "soft" }, t("close_sub"))), h("div", { className: "closing" }, open.map((d) => {
    const inp = h("input", { type: "text", inputMode: "numeric", id: "c" + d, autocomplete: "off" }), err = h("p", { className: "err", hidden: true, role: "alert" });
    return h("form", { noValidate: true, onsubmit: (e) => {
      e.preventDefault();
      const b = s.nights[d], bad = !isWhole(inp.value) ? t("num_err") : +inp.value > b ? t("more_err", { b: num(b) }) : "";
      inp.setAttribute("aria-invalid", !!bad); err.hidden = !bad; err.textContent = bad;
      if (bad) return inp.focus();
      s.extra = [...s.extra.filter((r) => r[0] !== d), [d, b, +inp.value]].sort((x, y) => (x[0] < y[0] ? -1 : 1));
      delete s.nights[d]; save(); render(); toast(t("saved", { n: num(plan().limit) }));
    } }, h("span", {}, h("b", {}, day(d, { weekday: "short", day: "numeric", month: "short" })), " ", h("span", { className: "soft" }, `${num(s.nights[d])} ${t("bookings").toLocaleLowerCase(state.lang)}`)), h("label", { htmlFor: "c" + d }, t("turned")), inp, h("button", { className: "btn" }, t("save")), err);
  })));
  return [
    h("section", {}, h("h1", {}, t("nights_h")), h("p", { className: "lead" }, t("nights_sub", { n: num(L) }))),
    cell(today, true), closing || "",
    h("section", {}, h("ol", { className: "weeks" }, Array.from({ length: lead }, () => h("span", { className: "gap" })), Array.from({ length: 28 }, (_, i) => cell(shift(i + 1)))),
      h("div", { className: "row noprint" }, h("button", { className: "btn", onclick: () => print() }, t("print"))), h("p", { className: "small soft", style: "max-width:70ch" }, t("count_note"))),
  ].filter(Boolean);
}

/* ---- data page ---- */
function download(name, text) {
  const a = h("a", { href: URL.createObjectURL(new Blob(["\uFEFF" + text], { type: "text/csv" })), download: name });
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function dataPage() {
  const title = h("h1", {}, t("data_h"));
  if (state.active !== "mine") return [h("section", {}, title, h("p", { className: "lead" }, t("data_sample")), h("div", { className: "row" }, h("button", { className: "btn main", onclick: () => { if (state.hotels.mine) { state.active = "mine"; save(); render(); } else setup(); } }, state.hotels.mine ? t("hotel_mine") : t("setup")))), h("section", {}, nightsTable())];
  const s = settings(), result = h("div", { className: "stack", "aria-live": "polite" });
  const read = (text) => {
    const { rows, bad } = parseNights(text);
    result.replaceChildren(rows.length ? h("p", {}, h("b", {}, t("found", { n: num(rows.length), a: day(rows[0][0]), b: day(rows.at(-1)[0]) }))) : h("p", { className: "err" }, t("none_found")),
      bad.length ? h("div", { className: "small soft" }, t("skipped", { n: num(bad.length) }), h("ul", {}, bad.slice(0, 5).map(([n, w]) => h("li", {}, t("line", { n, w: t("e_" + w) }))), bad.length > 5 && h("li", {}, "…"))) : "",
      rows.length ? h("div", {}, h("button", { className: "btn main", onclick: () => {
        const all = new Map(s.extra.map((r) => [r[0], r])); rows.forEach((r) => all.set(r[0], r));
        s.extra = [...all.values()].sort((x, y) => (x[0] < y[0] ? -1 : 1)); s.choice = null; save(); render(); toast(t("added", { n: num(rows.length) }));
      } }, t("add", { n: num(rows.length) }))) : "");
  };
  const file = h("input", { type: "file", className: "sr", accept: ".csv,.txt,.tsv,text/csv", onchange: async (e) => { if (e.target.files[0]) read(await e.target.files[0].text()); e.target.value = ""; } });
  const drop = h("label", { className: "drop", ondragover: (e) => { e.preventDefault(); drop.classList.add("over"); }, ondragleave: () => drop.classList.remove("over"), ondrop: async (e) => { e.preventDefault(); drop.classList.remove("over"); if (e.dataTransfer.files[0]) read(await e.dataTransfer.files[0].text()); } }, h("b", {}, t("drop")), h("span", { className: "soft" }, t("drop2")), file);
  const area = h("textarea", { id: "paste", rows: 4, placeholder: t("paste_ph") }), n = s.extra.length;
  return [
    h("section", {}, title, h("p", { className: "lead" }, t("data_sub")), h("p", {}, n ? h("b", {}, t("have", { n: num(n), a: day(s.extra[0][0]), b: day(s.extra.at(-1)[0]) })) : t("have_none"), " ", n < MIN_NIGHTS ? t("need", { n: MIN_NIGHTS - n }) : n < 90 ? t("few") : "")),
    h("section", {}, h("div", { className: "two" }, drop, h("div", { className: "stack" }, h("label", { htmlFor: "paste" }, t("paste")), area, h("div", { className: "row" }, h("button", { className: "btn", onclick: () => read(area.value) }, t("read"))))), result,
      h("div", { className: "row" }, h("button", { className: "btn quiet", onclick: () => download("fullhouse-template.csv", `date,bookings,turned_up\n${shift(-2)},120,96\n${shift(-1)},131,104\n`) }, t("template")))),
    n ? h("section", {}, nightsTable()) : "",
    h("section", {}, h("div", { className: "row" }, n > 0 && h("button", { className: "btn", onclick: () => download("fullhouse-nights.csv", "date,bookings,turned_up\n" + s.extra.map((r) => r.join(",")).join("\n") + "\n") }, t("export")), h("button", { className: "btn quiet", onclick: wipe }, t("wipe")))),
  ].filter(Boolean);
}
function nightsTable() {
  return h("div", { className: "stack" }, h("h2", {}, t("recent")), h("div", { className: "wide" }, h("table", { style: "max-width:560px" }, h("thead", {}, h("tr", {}, h("th", {}, t("date")), h("th", { className: "n" }, t("bookings")), h("th", { className: "n" }, t("turned")))),
    h("tbody", {}, history().slice(-10).reverse().map((r) => h("tr", {}, h("td", {}, day(r[0], { weekday: "short", day: "numeric", month: "short", year: "numeric" })), h("td", { className: "n" }, num(r[1])), h("td", { className: "n" }, num(r[2]))))))));
}
function modal(...kids) {
  const d = h("dialog", {}, kids); d.addEventListener("close", () => d.remove()); document.body.append(d); d.showModal(); return d;
}
function wipe() {
  const d = modal(h("form", { method: "dialog" }, h("h2", {}, t("wipe")), h("p", {}, t("wipe_q")), h("div", { className: "row" }, h("button", { className: "btn" }, t("cancel")), h("button", { className: "btn danger", type: "button", onclick: () => { delete state.hotels.mine; state.active = "resort"; save(); d.close(); render(true); } }, t("del")))));
}
function setup() {
  const fields = {}, fld = (k, label, val, min, max) => {
    const err = h("p", { className: "err", id: "e_" + k, hidden: true }), i = h("input", { type: "text", inputMode: "numeric", id: "s_" + k, value: val, autocomplete: "off", "aria-describedby": "e_" + k });
    fields[k] = () => { const ok = isWhole(i.value) && +i.value >= min && +i.value <= max; i.setAttribute("aria-invalid", !ok); err.hidden = ok; err.textContent = t("range_err", { a: min, b: num(max) }); if (!ok) { i.focus(); return null; } return +i.value; };
    return h("div", { className: "fld" }, h("label", { htmlFor: "s_" + k }, label), i, err);
  };
  const cur = h("select", { id: "s_cur" }, ["€", "₺", "$", "£"].map((c) => h("option", { selected: c === (state.lang === "tr" ? "₺" : "€") }, c)));
  const d = modal(h("form", { noValidate: true, onsubmit: (e) => {
    e.preventDefault();
    const v = {}; for (const k of ["walk", "show", "price", "rooms"]) v[k] = fields[k](); // last failing field keeps focus: the first on screen
    if (Object.values(v).includes(null)) return;
    state.hotels.mine = { ...v, cur: cur.value, nights: {}, extra: [] }; state.active = "mine"; save(); d.close();
    if (tab() === "plan") render(true); else location.hash = "plan";
  } }, h("div", {}, h("h2", {}, t("set_h")), h("p", { className: "soft" }, t("set_sub"))), fld("rooms", t("f_rooms"), "", 1, 2000), h("div", { className: "pair" }, fld("price", t("f_price"), "", 1, 99999), h("div", { className: "fld" }, h("label", { htmlFor: "s_cur" }, t("f_cur")), cur)),
    fld("show", t("f_show"), "", 20, 100), h("div", {}, fld("walk", t("f_walk"), "", 0, 99999), h("p", { className: "small soft" }, t("walk_help"))),
    h("div", { className: "row" }, h("button", { className: "btn main" }, t("start")), h("button", { className: "btn quiet", type: "button", onclick: () => d.close() }, t("cancel")))));
}

/* ---- proof page ---- */
const pf = { hotel: "resort", cap: "0.9", cost: "1.5" };
let asked = null;
function proofPage() {
  const table = h("div", { className: "stack" });
  const draw = () => {
    const e = EVIDENCE[`${pf.hotel}|${pf.cap}|${pf.cost}`], hi = Math.max(...["best", "careful", "rule", "all"].map((k) => e.vs_none[k][0]), 1);
    table.replaceChildren(h("table", { className: "proof" }, h("thead", {}, h("tr", {}, h("th", {}, t("p_pol")), h("th", {}, t("p_inc")), h("th", { className: "n" }, t("p_away")))),
      h("tbody", {}, ["best", "careful", "rule", "all"].map((k) => { const [v, a, b] = e.vs_none[k]; return h("tr", { className: k === "best" || k === "careful" ? "me" : "" }, h("td", {}, t("pol_" + k)),
        h("td", {}, h("div", { className: "bar", style: "" }, h("i", { style: `width:${Math.max(0, (100 * v) / hi)}%` }), pct(v / 100)), h("span", { className: "small soft" }, t("p_int", { a: pct(a / 100), b: pct(b / 100) }))), h("td", { className: "n", "data-l": t("p_away") + ":" }, num(e.walked_per_100_nights[k]))); }))),
      h("p", { className: "small soft" }, t("p_rooms", { n: e.rooms })));
  };
  const sel = (k, label, opts) => h("label", {}, t(label), h("select", { onchange: (e) => { pf[k] = e.target.value; draw(); } }, opts.map(([v, n]) => h("option", { value: v, selected: pf[k] === v }, t(n)))));
  draw();
  return [h("section", {}, h("h1", {}, t("proof_h")), h("p", { className: "lead" }, t("proof_sub"))),
    h("section", { className: "panel" }, h("div", { className: "filters" }, sel("hotel", "p_hotel", [["resort", "resort"], ["city", "city"]]), sel("cap", "p_cap", [["0.9", "cap09"], ["0.7", "cap07"], ["0.5", "cap05"]]), sel("cost", "p_cost", [["1.5", "x15"], ["3.0", "x30"]])), table),
    h("section", {}, h("h2", {}, t("p_lim_h")), h("ul", { className: "points" }, ["p_l1", "p_l2", "p_l3", "p_l4"].map((k) => h("li", {}, t(k))))),
    canAsk ? askBox() : ""].filter(Boolean);
}
function askBox() {
  const reply = h("div", { "aria-live": "polite" }), q = h("input", { type: "text", id: "ask", maxLength: 300, placeholder: t("ask_ph"), autocomplete: "off" }), btn = h("button", { className: "btn main" }, t("ask"));
  const show = () => asked && reply.replaceChildren(h("div", { className: "reply" }, h("p", { className: "soft" }, asked.q), asked.answer, asked.tool_calls.length ? h("details", { className: "small" }, h("summary", {}, t("ask_how")), asked.tool_calls.map((c) => h("div", {}, h("code", {}, `${c.tool}(${Object.entries(c.args).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join(", ")})`)))) : ""));
  const send = async (text) => {
    if (!text.trim() || btn.disabled) return;
    btn.disabled = true; reply.replaceChildren(h("p", { className: "soft" }, t("asking")));
    try { const r = await fetch("api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: text.trim() }) }); if (!r.ok) throw r; asked = { q: text.trim(), ...(await r.json()) }; q.value = ""; show(); }
    catch { reply.replaceChildren(h("p", { className: "err" }, t("ask_err"))); }
    btn.disabled = false;
  };
  show();
  return h("section", {}, h("div", { className: "stack", style: "gap:4px" }, h("label", { htmlFor: "ask" }, h("h2", {}, t("ask_h"))), h("p", { className: "soft" }, t("ask_note"))), h("form", { className: "ask", onsubmit: (e) => { e.preventDefault(); send(q.value); } }, q, btn), h("div", { className: "row" }, t("ask_ex").map((x) => h("button", { className: "btn", onclick: () => send(x) }, x))), reply);
}

/* ---- start ---- */
(async () => {
  try {
    [SAMPLES, EVIDENCE] = await Promise.all(["data/samples.json", "data/evidence.json"].map(async (u) => { const r = await fetch(u); if (!r.ok) throw r; return r.json(); }));
  } catch { $("#main").replaceChildren(h("p", {}, t("load_err"))); return; }
  if (state.active !== "mine" && !SAMPLES[state.active]) state.active = "resort";
  if (state.active === "mine" && !state.hotels.mine) state.active = "resort";
  addEventListener("hashchange", () => render(true));
  render();
  try { canAsk = (await fetch("api/health")).ok; if (canAsk && tab() === "proof") render(); } catch { /* static hosting: no questions */ }
})();
