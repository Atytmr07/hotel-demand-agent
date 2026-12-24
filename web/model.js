// The booking-limit model. Same function as src/hotel_agent/planner.py (tests/test_web.py compares them).
// history: [[date, bookings, turnedUp], ...]; ratio: cost of turning a guest away, in room prices.

export function outcome(limit, history, rooms, ratio) {
  let income = 0, away = 0, awayNights = 0, empty = 0, base = 0;
  for (const [, b, t] of history) {
    const show = b > 0 ? t / b : 0;
    const s = Math.min(limit, b) * show, s0 = Math.min(rooms, b) * show;
    const over = Math.max(s - rooms, 0);
    income += Math.min(s, rooms) - ratio * over;
    base += Math.min(s0, rooms);
    away += over;
    if (over >= 0.5) awayNights++;
    empty += Math.max(rooms - s, 0);
  }
  const n = history.length || 1;
  return { income: income / n, base: base / n, away: away / n, awayNights: awayNights / n, empty: empty / n };
}

export function suggest(history, rooms, ratio) {
  let top = rooms;
  for (const [, b] of history) top = Math.max(top, b);
  const v = [];
  for (let L = rooms; L <= top; L++) v.push(outcome(L, history, rooms, ratio).income);
  const max = Math.max(...v);
  const best = rooms + v.findIndex((x) => x >= max - 1e-9);
  // lowest limit that still earns 99% of the best: fewer guests turned away for almost the same income
  const careful = rooms + v.findIndex((x) => x >= 0.99 * max - 1e-9);
  return { best, careful, top };
}

export const quickLimit = (rooms, showRate) => Math.max(rooms, Math.round(rooms / showRate));

const DATE = /^(\d{1,4})[-./](\d{1,2})[-./](\d{1,4})/;
const pad = (n) => String(n).padStart(2, "0");

function toISO(parts, monthFirst) {
  let [a, b, c] = parts, y, m, d;
  if (a > 31) [y, m, d] = [a, b, c];
  else [y, m, d] = monthFirst ? [c, a, b] : [c, b, a];
  if (y < 100) y += 2000;
  const t = new Date(Date.UTC(y, m - 1, d));
  return t.getUTCFullYear() === y && t.getUTCMonth() === m - 1 && t.getUTCDate() === d ? `${y}-${pad(m)}-${pad(d)}` : null;
}

// Reads text from a CSV file or cells pasted from a spreadsheet: date, bookings, turned up.
export function parseNights(text) {
  const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/).map((l, i) => [i + 1, l.trim()]).filter(([, l]) => l);
  if (!lines.length) return { rows: [], bad: [] };
  const sep = ["\t", ";", ","].find((s) => lines[0][1].includes(s)) || ",";
  const cells = lines.map(([n, l]) => [n, l.split(sep).map((c) => c.trim().replace(/^"|"$/g, ""))]);
  const parts = (c) => { const m = DATE.exec(c || ""); return m && m.slice(1).map(Number); };
  const monthFirst = cells.some(([, c]) => { const p = parts(c[0]); return p && p[0] <= 12 && p[1] > 12; });
  const byDate = new Map(), bad = [];
  cells.forEach(([n, c], i) => {
    const p = parts(c[0]);
    if (!p && i === 0) return; // header
    const iso = p && toISO(p, monthFirst);
    const whole = (x) => (/^\d+([.,]0+)?$/.test(x || "") ? parseInt(x, 10) : NaN);
    const b = whole(c[1]), t = whole(c[2]);
    if (!iso) bad.push([n, "date"]);
    else if (Number.isNaN(b) || Number.isNaN(t)) bad.push([n, "number"]);
    else if (t > b) bad.push([n, "more"]);
    else byDate.set(iso, [iso, b, t]);
  });
  return { rows: [...byDate.values()].sort((x, y) => (x[0] < y[0] ? -1 : 1)), bad };
}
