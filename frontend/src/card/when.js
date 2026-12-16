/**
 * 2.5.0b2: start-time picker of the print dialog (replaces <input type="datetime-local">).
 *
 * Coarse and fine in one place, like the Android clock:
 *  * quick chips ("In 1 h", "Today 20:00", "Tomorrow 07:00", "Right after"),
 *  * day chips (today / tomorrow / the day after) plus a small month calendar,
 *  * a clock face – double ring for the hours (inner 0–11, outer 12–23), then the minutes;
 *    a tap snaps to 5 minutes, dragging is minute-exact, keys ±1 / ±5 (PageUp/PageDown).
 *
 * The value stays what the dialog always kept: local browser time "YYYY-MM-DDTHH:MM" in
 * g.startAt ("" = no start time). Everything here is plain functions on that string; the
 * dialog renders the HTML and calls wireWhen() once per render. No timers, no polling – the
 * pointer handlers only redraw the SVG while dragging and render the dialog on release.
 *
 * 2.7: "Fertig um" – with g.endMode the picked time is the wanted end. The dialog passes
 * `plan` (expected duration incl. the start sequence, see planDuration) and computes the
 * start from it (planStart); only ends that can still be reached are offered.
 */

import { esc } from "../format.js";
import { LOCALE, tr } from "../i18n.js";

const pad = (n) => String(n).padStart(2, "0");
/** Date -> "YYYY-MM-DD" in browser time. */
export const dayKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
/** Date -> "YYYY-MM-DDTHH:MM" in browser time. */
export const localKey = (d) => `${dayKey(d)}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
/** "YYYY-MM-DDTHH:MM" -> Date (browser time) or null. */
export function parseLocal(v) {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(v || "");
  return m ? new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]) : null;
}

/** Day offset of `d` from today (0 = today, 1 = tomorrow, …), by calendar day. */
function dayOffset(d, now = new Date()) {
  const a = new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const b = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((a - b) / 86400000);
}

/** "heute" / "morgen" / "übermorgen" / "Fr., 5. Dez." */
export function dayWord(d, now = new Date()) {
  const off = dayOffset(d, now);
  if (off === 0) return tr("heute");
  if (off === 1) return tr("morgen");
  if (off === 2) return tr("übermorgen");
  return d.toLocaleDateString(LOCALE, { weekday: "short", day: "numeric", month: "short" });
}

/** Minutes -> "9 h 36 min" / "25 min". */
export function span(min) {
  const h = Math.floor(min / 60);
  const m = min % 60;
  return h ? (m ? `${h} h ${m} min` : `${h} h`) : `${m} min`;
}

/** Quick picks; ones already in the past are left out. Values are local keys. */
export function quickPicks(now = new Date()) {
  const at = (off, h, m = 0) => new Date(now.getFullYear(), now.getMonth(), now.getDate() + off, h, m);
  // "in 1 h" rounded up to the next 5 minutes
  const in1 = new Date(now.getTime() + 3600000);
  in1.setSeconds(0, 0);
  in1.setMinutes(Math.ceil(in1.getMinutes() / 5) * 5);
  const out = [{ label: tr("In 1 Std."), value: localKey(in1) }];
  for (const [h, label] of [[20, tr("Heute 20:00")], [22, tr("Heute 22:00")]]) {
    const d = at(0, h);
    if (d > now) out.push({ label, value: localKey(d) });
  }
  out.push({ label: tr("Morgen 07:00"), value: localKey(at(1, 7)) });
  return out;
}

/** "Start: morgen 07:30 (in 9 h 36 min)" – or the past-time note. */
export function whenSummary(v, now = new Date()) {
  const d = parseLocal(v);
  if (!d) return "";
  const time = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  const min = Math.round((d - now) / 60000);
  return min > 0
    ? tr("Start: {day} {time} (in {span})", { day: dayWord(d, now), time, span: span(min) })
    : tr("Start: {day} {time}", { day: dayWord(d, now), time });
}

/**
 * 2.7: expected duration of a print in seconds (null without slicer time):
 * slicer time × this printer's speed factor + start sequence (rest of the sequence,
 * bed leveling if on, flow calibration per head used if on). `model` comes from the
 * integration (files sensor, start_model); without it the start values apply.
 */
export function planDuration(slicerS, { leveling, flow, heads }, model) {
  if (!(slicerS > 0)) return null;
  const m = { base_s: 305, leveling_s: 405, flow_head_s: 120, factor: 1, ...(model || {}) };
  const factor = m.factor > 0.3 && m.factor < 3 ? m.factor : 1;
  const parts = { base: m.base_s, leveling: leveling ? m.leveling_s : 0, flow: flow ? m.flow_head_s * Math.max(1, heads || 1) : 0 };
  const prep = parts.base + parts.leveling + parts.flow;
  return { total: Math.round(slicerS * factor + prep), prep, parts, factor, heads: Math.max(1, heads || 1), slicer: slicerS };
}

/** 2.7: start key for an end key and a duration (seconds), rounded down to the minute. */
export function planStart(endKey, totalS) {
  const end = parseLocal(endKey);
  if (!end || !(totalS > 0)) return "";
  return localKey(new Date(end.getTime() - Math.ceil(totalS / 60) * 60000));
}

/** 2.7: "HH:MM" (with the day word unless today). */
function clock(d, now) {
  const t = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  return dayOffset(d, now) === 0 ? t : `${dayWord(d, now)} ${t}`;
}

/** True when the picked time lies in the past (planning is then blocked). */
export const whenPast = (v, now = new Date()) => {
  const d = parseLocal(v);
  return !!d && d <= now;
};

/* ---------- clock face ---------- */

const C = 120; // centre of the 240×240 viewBox
const R_OUT = 96;
const R_IN = 62;

/** Point on the face for `i` of 12 steps at radius r (0 = top, clockwise). */
const pt = (i, r) => {
  const a = (i / 12) * 2 * Math.PI;
  return [C + r * Math.sin(a), C - r * Math.cos(a)];
};

/** SVG content (no <svg> tag) for step "h" or "m" with the current hour/minute. */
export function clockFace(step, h, m) {
  let hand;
  let nums = "";
  if (step === "h") {
    const inner = h < 12;
    hand = pt(h % 12, inner ? R_IN : R_OUT);
    for (let i = 0; i < 12; i++) {
      const [ox, oy] = pt(i, R_OUT);
      const [ix, iy] = pt(i, R_IN);
      nums += `<text x="${ox}" y="${oy}" class="${h === i + 12 ? "on" : ""}">${i + 12}</text>`
        + `<text x="${ix}" y="${iy}" class="in ${h === i ? "on" : ""}">${pad(i)}</text>`;
    }
  } else {
    hand = pt(m / 5, R_OUT);
    for (let i = 0; i < 12; i++) {
      const [x, y] = pt(i, R_OUT);
      nums += `<text x="${x}" y="${y}" class="${m === i * 5 ? "on" : ""}">${pad(i * 5)}</text>`;
    }
  }
  return `<circle cx="${C}" cy="${C}" r="116" class="face"></circle>`
    + `<line x1="${C}" y1="${C}" x2="${hand[0]}" y2="${hand[1]}" class="hand"></line>`
    + `<circle cx="${C}" cy="${C}" r="4" class="pin"></circle>`
    + `<circle cx="${hand[0]}" cy="${hand[1]}" r="18" class="knob"></circle>${nums}`;
}

/** Pointer position (client px) -> {h} or {m} on the face of `svg`. */
function pick(svg, step, x, y, exact) {
  const b = svg.getBoundingClientRect();
  const s = 240 / (b.width || 240);
  const dx = (x - b.left) * s - C;
  const dy = (y - b.top) * s - C;
  let a = Math.atan2(dx, -dy); // 0 at the top, clockwise
  if (a < 0) a += 2 * Math.PI;
  if (step === "h") {
    const i = Math.round(a / (Math.PI / 6)) % 12;
    // nearer the inner ring -> 0–11, else 12–23
    return { h: Math.hypot(dx, dy) < (R_IN + R_OUT) / 2 ? i : i + 12 };
  }
  const raw = Math.round(a / (Math.PI / 30)) % 60;
  return { m: exact ? raw : (Math.round(raw / 5) * 5) % 60 };
}

/* ---------- month calendar ---------- */

/** Month grid for "YYYY-MM" (weeks start on Monday); past days disabled. */
export function monthGrid(month, selDay, now = new Date()) {
  const [y, mo] = month.split("-").map(Number);
  const first = new Date(y, mo - 1, 1);
  const days = new Date(y, mo, 0).getDate();
  const lead = (first.getDay() + 6) % 7;
  const today = dayKey(now);
  const names = [];
  for (let i = 0; i < 7; i++) {
    names.push(`<span class="cal-wd">${esc(new Date(2024, 0, 1 + i).toLocaleDateString(LOCALE, { weekday: "narrow" }))}</span>`);
  }
  let cells = "<span></span>".repeat(lead);
  for (let d = 1; d <= days; d++) {
    const key = `${y}-${pad(mo)}-${pad(d)}`;
    cells += `<button type="button" class="cal-day" data-calday="${key}"
      ${key < today ? "disabled" : ""} aria-pressed="${key === selDay}" ${key === today ? 'data-today="1"' : ""}>${d}</button>`;
  }
  const title = first.toLocaleDateString(LOCALE, { month: "long", year: "numeric" });
  const thisMonth = today.slice(0, 7);
  return `<div class="cal" data-cal>
      <div class="cal-head">
        <button type="button" class="icon ghost" data-calnav="-1" ${month <= thisMonth ? "disabled" : ""} title="${tr("Vorheriger Monat")}"><ha-icon icon="mdi:chevron-left"></ha-icon></button>
        <span>${esc(title)}</span>
        <button type="button" class="icon ghost" data-calnav="1" title="${tr("Nächster Monat")}"><ha-icon icon="mdi:chevron-right"></ha-icon></button>
      </div>
      <div class="cal-grid">${names.join("")}${cells}</div>
    </div>`;
}

/* ---------- the whole picker ---------- */

/**
 * HTML of the picker. `g` is the dialog state (startAt, afterPrev, whenStep, whenOpen,
 * calMonth); `canAfter` shows the "right after" chip; `latest` labels it as the latest start.
 */
export function whenHtml(g, { canAfter, latest, busy, plan }) {
  const now = new Date();
  const d = parseLocal(g.startAt);
  const dis = busy ? "disabled" : "";
  // 2.7: "Fertig um" needs the slicer time and no start condition (that sets the latest start)
  const endMode = !!(g.endMode && plan && !latest && !g.afterPrev);
  const fits = (v) => !endMode || parseLocal(planStart(v, plan.total)) > now;
  const quick = quickPicks(now).filter((q) => fits(q.value)).map((q) => `<button type="button" class="chip" data-whenq="${q.value}"
      aria-pressed="${!g.afterPrev && g.startAt === q.value}" ${dis}>${esc(q.label)}</button>`).join("");
  const modes = plan && !latest && !g.afterPrev ? `<div class="chips when-mode" role="radiogroup" aria-label="${tr("Zeit bezieht sich auf")}">
      <button type="button" class="chip" data-whenmode="start" aria-pressed="${!endMode}" ${dis}><ha-icon icon="mdi:play-outline"></ha-icon>${tr("Start um")}</button>
      <button type="button" class="chip" data-whenmode="end" aria-pressed="${endMode}" ${dis}><ha-icon icon="mdi:flag-checkered"></ha-icon>${tr("Fertig um ca.")}</button>
    </div>` : "";
  const after = canAfter ? `<button type="button" class="chip" data-whenafter aria-pressed="${!!g.afterPrev}" ${dis}>
      <ha-icon icon="mdi:transfer-right"></ha-icon>${tr("Direkt danach")}</button>` : "";
  const own = `<button type="button" class="chip" data-whenown aria-pressed="${!!(g.whenOpen && !g.afterPrev)}" ${dis}>
      <ha-icon icon="mdi:clock-edit-outline"></ha-icon>${tr("Eigene Zeit")}</button>`;
  let body = "";
  if (d && !g.afterPrev) {
    const startKey = endMode ? planStart(g.startAt, plan.total) : g.startAt;
    const late = whenPast(startKey, now);
    const text = endMode
      ? tr("Fertig ca. {end} · Start {start}", { end: clock(d, now), start: clock(parseLocal(startKey), now) })
      : whenSummary(g.startAt, now);
    body += `<div class="when-sum${late ? " past" : ""}" data-whensum>
        <ha-icon icon="${endMode ? "mdi:flag-checkered" : "mdi:calendar-clock"}"></ha-icon>
        <button type="button" class="when-edit" data-whenown ${dis}>${esc(text)}</button>
        <button type="button" class="icon ghost" data-whenclear title="${tr("Startzeit entfernen")}" ${dis}><ha-icon icon="mdi:close"></ha-icon></button>
      </div>`;
    if (late && endMode && !whenPast(g.startAt, now)) {
      const first = new Date(now.getTime() + Math.ceil(plan.total / 60) * 60000);
      body += `<div class="map-issue" style="color:var(--u1-error)" data-whenlate><ha-icon icon="mdi:clock-alert-outline"></ha-icon>${tr("Passt nicht mehr: frühestens fertig ca. {t}.", { t: clock(first, now) })}</div>`;
    } else if (late) {
      body += `<div class="map-issue" style="color:var(--u1-error)"><ha-icon icon="mdi:clock-alert-outline"></ha-icon>${tr("Diese Zeit ist schon vorbei.")}</div>`;
    }
  }
  if (endMode) {
    const p = plan.parts;
    const parts = [
      p.base ? tr("Ablauf {m} min", { m: Math.round(p.base / 60) }) : "",
      p.leveling ? tr("Bettnivellierung {m} min", { m: Math.round(p.leveling / 60) }) : "",
      p.flow ? tr("Flusskalibrierung {n} × {m} min", { n: plan.heads, m: Math.round(p.flow / plan.heads / 60) }) : "",
    ].filter(Boolean).join(", ");
    body += `<div class="t-label" data-whenplan>${esc(tr("Ungefähr: beruht auf der Slicer-Zeit ({slicer}) plus ca. {prep} für den Druckstart ({parts}).", {
      slicer: span(Math.round(plan.slicer / 60)), prep: span(Math.round(plan.prep / 60)), parts,
    }))}${Math.abs(plan.factor - 1) >= 0.03 ? ` ${esc(tr("Die Slicer-Zeit ist mit ×{f} angepasst (wie genau dieser Drucker bisher war).", { f: plan.factor.toFixed(2).replace(".", ",") }))}` : ""}</div>`;
  }
  if (g.whenOpen && !g.afterPrev) {
    const sel = d || new Date(now.getTime() + 3600000);
    const selDay = dayKey(sel);
    const dayChips = [0, 1, 2].map((off) => {
      const dd = new Date(now.getFullYear(), now.getMonth(), now.getDate() + off);
      return `<button type="button" class="chip" data-whenday="${dayKey(dd)}" aria-pressed="${d && selDay === dayKey(dd)}" ${dis}>${esc(dayWord(dd, now))}</button>`;
    }).join("");
    const far = d && dayOffset(d, now) > 2;
    const step = g.whenStep === "m" ? "m" : "h";
    const h = sel.getHours();
    const m = sel.getMinutes();
    body += `<div class="when-pick">
        <div class="chips">${dayChips}
          <button type="button" class="chip" data-whencal aria-pressed="${!!g.calOpen || far}" ${dis}>
            <ha-icon icon="mdi:calendar-month-outline"></ha-icon>${far ? esc(dayWord(sel, now)) : tr("Datum …")}</button></div>
        ${g.calOpen ? monthGrid(g.calMonth || selDay.slice(0, 7), d ? selDay : "", now) : ""}
        <div class="when-time">
          <button type="button" class="when-hm" data-whenstep="h" aria-pressed="${step === "h"}" ${dis}>${pad(h)}</button><span>:</span>
          <button type="button" class="when-hm" data-whenstep="m" aria-pressed="${step === "m"}" ${dis}>${pad(m)}</button>
        </div>
        <svg class="clock" viewBox="0 0 240 240" data-clock="${step}" tabindex="0" role="slider"
          aria-label="${step === "h" ? tr("Stunde") : tr("Minute")}" aria-valuemin="0" aria-valuemax="${step === "h" ? 23 : 59}"
          aria-valuenow="${step === "h" ? h : m}">${clockFace(step, h, m)}</svg>
        <div class="t-label">${step === "h" ? tr("Stunde wählen: innen 0–11, außen 12–23.") : tr("Antippen rastet auf 5 Minuten, Ziehen ist minutengenau.")}</div>
      </div>`;
  }
  return `<div class="when" data-when>
      <div class="pause-in when-label"><ha-icon icon="mdi:clock-outline"></ha-icon>
        <span>${latest ? tr("Spätestens um (optional)") : endMode ? tr("Endzeit (Warteschlange)") : tr("Startzeit (Warteschlange)")}</span></div>
      ${modes}
      <div class="chips">${quick}${after}${own}</div>
      ${body}
    </div>`;
}

/**
 * Wire the picker inside `root`. `g` is the dialog state, `render()` re-renders the dialog.
 * Only the clock redraws itself while a finger moves; every other change renders once.
 */
export function wireWhen(root, g, render, plan = null) {
  const q = (sel, fn) => root.querySelectorAll(sel).forEach((el) => el.addEventListener("click", (ev) => { ev.preventDefault(); fn(el); }));
  // default: in 1 h – as an end time ("Fertig um") the first end that fits, plus 15 min
  const base = () => parseLocal(g.startAt) || (() => {
    const ahead = g.endMode && plan ? (Math.ceil(plan.total / 60) + 15) * 60000 : 3600000;
    const d = new Date(Date.now() + ahead);
    d.setSeconds(0, 0);
    d.setMinutes(Math.ceil(d.getMinutes() / 5) * 5);
    return d;
  })();
  q("[data-whenmode]", (el) => {
    const end = el.dataset.whenmode === "end";
    if (end === !!g.endMode) return;
    // keep the moment: a start becomes its end and the other way round
    if (g.startAt && plan) {
      const d = parseLocal(g.startAt);
      const ms = Math.ceil(plan.total / 60) * 60000;
      g.startAt = localKey(new Date(d.getTime() + (end ? ms : -ms)));
    }
    g.endMode = end;
    render();
  });
  q("[data-whenq]", (el) => { g.afterPrev = false; g.startAt = el.dataset.whenq; g.whenOpen = false; g.calOpen = false; render(); });
  q("[data-whenafter]", () => { g.afterPrev = !g.afterPrev; if (g.afterPrev) { g.whenOpen = false; g.calOpen = false; } render(); });
  q("[data-whenown]", () => {
    g.afterPrev = false;
    g.whenOpen = !g.whenOpen;
    if (g.whenOpen) { g.startAt = localKey(base()); g.whenStep = "h"; }
    g.calOpen = false;
    render();
  });
  q("[data-whenclear]", () => { g.startAt = ""; g.whenOpen = false; g.calOpen = false; render(); });
  q("[data-whenday]", (el) => { const d = base(); const [y, mo, da] = el.dataset.whenday.split("-").map(Number); d.setFullYear(y, mo - 1, da); g.startAt = localKey(d); g.calOpen = false; render(); });
  q("[data-whencal]", () => { g.calOpen = !g.calOpen; g.calMonth = dayKey(base()).slice(0, 7); render(); });
  q("[data-calnav]", (el) => {
    const [y, mo] = (g.calMonth || dayKey(new Date()).slice(0, 7)).split("-").map(Number);
    const d = new Date(y, mo - 1 + Number(el.dataset.calnav), 1);
    g.calMonth = `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
    render();
  });
  q("[data-calday]", (el) => { const d = base(); const [y, mo, da] = el.dataset.calday.split("-").map(Number); d.setFullYear(y, mo - 1, da); g.startAt = localKey(d); g.calOpen = false; render(); });
  q("[data-whenstep]", (el) => { g.whenStep = el.dataset.whenstep; render(); });

  const svg = root.querySelector("svg[data-clock]");
  if (!svg) return;
  const step = svg.dataset.clock;
  const apply = (v) => {
    const d = base();
    if (v.h !== undefined) d.setHours(v.h);
    if (v.m !== undefined) d.setMinutes(v.m);
    g.startAt = localKey(d);
    return d;
  };
  // redraw only the face and the digits while dragging (keeps the pointer capture)
  const redraw = (d) => {
    svg.innerHTML = clockFace(step, d.getHours(), d.getMinutes());
    svg.setAttribute("aria-valuenow", String(step === "h" ? d.getHours() : d.getMinutes()));
    const hm = root.querySelectorAll(".when-hm");
    if (hm[0]) hm[0].textContent = pad(d.getHours());
    if (hm[1]) hm[1].textContent = pad(d.getMinutes());
  };
  let drag = null;
  svg.addEventListener("pointerdown", (ev) => {
    drag = { x: ev.clientX, y: ev.clientY, moved: false };
    try { svg.setPointerCapture(ev.pointerId); } catch (_) { /* not supported (tests) */ }
    redraw(apply(pick(svg, step, ev.clientX, ev.clientY, false)));
  });
  svg.addEventListener("pointermove", (ev) => {
    if (!drag) return;
    if (Math.hypot(ev.clientX - drag.x, ev.clientY - drag.y) > 4) drag.moved = true;
    if (drag.moved) redraw(apply(pick(svg, step, ev.clientX, ev.clientY, true)));
  });
  const end = (ev) => {
    if (!drag) return;
    // a tap snaps the minutes to 5, a drag keeps them exact; after the hour come the minutes
    apply(pick(svg, step, ev.clientX, ev.clientY, drag.moved));
    drag = null;
    if (step === "h") g.whenStep = "m";
    render();
  };
  svg.addEventListener("pointerup", end);
  svg.addEventListener("pointercancel", () => { drag = null; render(); });
  svg.addEventListener("keydown", (ev) => {
    const d = base();
    const big = ev.key === "PageUp" || ev.key === "PageDown" || ev.shiftKey;
    const dir = { ArrowUp: 1, ArrowRight: 1, PageUp: 1, ArrowDown: -1, ArrowLeft: -1, PageDown: -1 }[ev.key];
    if (ev.key === "Enter" && step === "h") { ev.preventDefault(); g.whenStep = "m"; render(); return; }
    if (!dir) return;
    ev.preventDefault();
    if (step === "h") d.setHours((d.getHours() + dir * (big ? 5 : 1) + 24) % 24);
    else d.setMinutes((d.getMinutes() + dir * (big ? 5 : 1) + 60) % 60);
    g.startAt = localKey(d);
    // render once (summary, overlap note) and keep the focus on the new face
    render();
    const nf = root.querySelector("svg[data-clock]");
    if (nf && typeof nf.focus === "function") nf.focus();
  });
}
