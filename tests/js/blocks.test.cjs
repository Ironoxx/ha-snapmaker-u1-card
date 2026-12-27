// 2.2: building block card (snapmaker-u1-section-card), spool fill level and turning
// spool, usage of the last print per head, slicer preview in the job panel.
const fs = require("fs");
const path = require("path");
const assert = require("assert");
const { JSDOM } = require("jsdom");
const { asMachine } = require("./machine-fixture.cjs");

const src = fs.readFileSync(path.join(__dirname, "../../custom_components/snapmaker_u1_card/frontend/snapmaker-u1-card.js"), "utf8");
const dom = new JSDOM(`<!doctype html><body></body>`, { runScripts: "outside-only", pretendToBeVisual: true });
const w = dom.window;
w.HTMLCanvasElement.prototype.getContext = () => null;
w.setInterval = () => 0;
w.eval(src);

const P = "u1";
const reg = {}, states = {};
const add = (id, state, attrs = {}, platform = "moonraker", tk) => {
  states[id] = { entity_id: id, state, attributes: attrs };
  reg[id] = { entity_id: id, platform, translation_key: tk };
};
add(`sensor.${P}_printer_state`, "ready");
add(`sensor.${P}_current_print_state`, "standby");
const slots = [
  { index: 0, loaded: true, type: "PLA", vendor: "Generic", color: "#000000", colors: ["#000000"] },
  { index: 1, loaded: true, type: "PLA", vendor: "Generic", color: "#FFFFFF", colors: ["#FFFFFF"] },
  { index: 2, loaded: false, type: null, vendor: null, color: null, colors: [] },
  { index: 3, loaded: false, type: null, vendor: null, color: null, colors: [] },
];
const spools = [
  { id: 1, name: "PLA Schwarz", vendor: "Generic", material: "PLA", color: "#000000", remaining_weight: 650, initial_weight: 1000 },
  { id: 3, name: "PLA Weiss", vendor: "Generic", material: "PLA", color: "#FFFFFF", remaining_weight: 100, initial_weight: 1000 },
];
add("sensor.u1c_filamente", "2", { slots, preferences: {}, entry_id: "E1",
  spoolman: { online: true, error: null, url: "http://sm:7912", low: 50, deduct: true, pending: [], spools,
    slots: { 0: { ...spools[0], manual: false }, 1: { ...spools[1], manual: false }, 2: null, 3: null } } },
"snapmaker_u1_card", "filaments");
add("sensor.u1c_druckdateien", "0", { entry_id: "E1", files: [] }, "snapmaker_u1_card", "files");
add("sensor.u1c_druckhistorie", "1", { entry_id: "E1", prints: [{
  file: "drache.gcode", name: "Drache", result: "complete", ended: "2026-11-07T10:00:00+00:00", duration: 3600,
  filament_g: 50, map_table: [1, 0],
  filaments: [{ index: 0, type: "PLA", color: "#FFFFFF", weight: 40, used: true }, { index: 1, type: "PLA", color: "#000000", weight: 10, used: true }],
  spools: [{ slot: 1, spool_id: 3, grams: 40, before: 140, after: 100, booked: true }],
}] }, "snapmaker_u1_card", "history");

const hass = () => ({ ...asMachine(states, reg), locale: { language: "de" },
  callService: async () => {} });
const make = (type, cfg) => {
  const c = w.document.createElement(type);
  c.setConfig({ type: `custom:${type}`, ...cfg });
  w.document.body.appendChild(c);
  c.hass = hass();
  return c;
};
const R = (c) => c.shadowRoot.getElementById("u1card");

// 1. Building block card: picker entry, stub, only the chosen sections in their order
const entry = w.customCards.find((c) => c.type === "snapmaker-u1-section-card");
assert.ok(entry && /Bereich/.test(entry.name), "Eintrag im Karten-Picker");
const Section = w.customElements.get("snapmaker-u1-section-card");
assert.deepStrictEqual(JSON.parse(JSON.stringify(Section.getStubConfig())), { type: "custom:snapmaker-u1-section-card", show: ["job"] });
assert.ok(Section.getConfigForm().schema.some((f) => f.name === "show"), "Editor: Bereiche wählen");
let card = make("snapmaker-u1-section-card", { show: ["toolheads", "job", "toolheads"] });
assert.strictEqual(card._cfg.layout, "bare");
assert.ok(!R(card).querySelector("[data-tab]"), "keine Reiter");
assert.ok(!R(card).querySelector(".head"), "kein Kopf");
const panels = [...R(card).querySelectorAll(".layout.bare > .panel")];
assert.strictEqual(panels.length, 2, "doppelte Bereiche nur einmal");
assert.ok(/Druckköpfe/.test(panels[0].textContent) && /Letzter Druck/.test(panels[1].textContent), "Reihenfolge aus show");
assert.ok(!card.hasAttribute("bare-one"));
card = make("snapmaker-u1-section-card", {});
assert.deepStrictEqual([...card._cfg.show], ["job"], "Standard: Druckauftrag");
assert.ok(card.hasAttribute("bare-one"), "ein Bereich: HA-Kartenrahmen ist das Panel");
// the full card keeps head and tabs; layout scroll follows the order of show
card = make("snapmaker-u1-card", { layout: "scroll", show: ["toolheads", "job"] });
const order = [...R(card).querySelectorAll(".layout > .panel")].map((p) => p.textContent);
assert.ok(/Druckköpfe/.test(order[0]), "scroll: Reihenfolge aus show");

// 2. Spool fill from Spoolman (remaining / net weight), unknown without Spoolman spool
card = make("snapmaker-u1-card", { show: ["toolheads"] });
const fills = [...R(card).querySelectorAll(".head-card svg.spool")].map((s) => s.dataset.fill);
assert.deepStrictEqual(fills, ["65", "10", "", ""]);
assert.ok(!R(card).querySelector("svg.spool.spin"), "nichts dreht sich ohne Druck");
// printing on head 1: its spool turns
states[`sensor.${P}_current_print_state`].state = "printing";
card.hass = hass();
card._d.heads.forEach((h) => { h.active = h.idx === 0; });
card._renderKey = null; card._render();
assert.strictEqual(R(card).querySelectorAll("svg.spool.spin").length, 1, "aktiver Kopf dreht");
states[`sensor.${P}_current_print_state`].state = "standby";

// 3. Usage of the last print per head: bars by weight, details on tap
card = make("snapmaker-u1-card", { show: ["job"] });
const chart = R(card).querySelector("[data-usage]");
assert.ok(chart, "Verbrauchsgrafik");
const rows = [...chart.querySelectorAll(".use-row")].map((r) => r.textContent.replace(/\s+/g, " ").trim());
// logical filament 0 -> head 2 (map_table), 40 g first
assert.ok(/^Kopf 2|^T1|2/.test(rows[0]) && /40 g/.test(rows[0]), rows[0]);
assert.ok(/10 g/.test(rows[1]));
assert.ok(chart.querySelector(".use-detail").hidden, "Details zu");
chart.click();
assert.strictEqual(chart.getAttribute("aria-expanded"), "true");
assert.ok(!chart.querySelector(".use-detail").hidden);
assert.ok(/#3/.test(chart.textContent) && /140 g → 100 g/.test(chart.textContent), "Spoolman vorher → nachher");

// 4. 2.2b2: machine state (calibration) in the status, messages section, load/unload reasons
const loaded = { module: true, at_feeder: true, auto: true, state: "load_finish", error: "ok", in_head: true, sensor_on: true };
const empty = { module: true, at_feeder: false, auto: true, state: "wait", error: "ok", in_head: false, sensor_on: true };
add("sensor.u1c_druckerwerte", "ready", { entry_id: "E1",
  values: { machine_state: "xyz_offset_calibrate", filament_feed: { 0: loaded, 1: empty, 2: { ...empty, at_feeder: true }, 3: { ...empty, error: "jam" } } },
  attrs: { machine_state: { action: "wait_nozzle_cooling", head: 1, needs_user: false } } }, "snapmaker_u1_card", "machine");
card = make("snapmaker-u1-card", { show: ["toolheads"] });
assert.match(card._statusLabel(), /^XYZ-Kalibrierung · Düse kühlt ab \(Kopf 2\)$/, card._statusLabel());
assert.strictEqual(card._statusTone(), "active");
assert.strictEqual(card._filamentBlocked(0, "load"), "Im Kopf ist schon Filament.");
assert.strictEqual(card._filamentBlocked(0, "unload"), "");
assert.strictEqual(card._filamentBlocked(1, "load"), "Am Einzug steckt kein Filament.");
assert.strictEqual(card._filamentBlocked(1, "unload"), "Im Kopf ist kein Filament.");
assert.strictEqual(card._filamentBlocked(2, "load"), "");
assert.strictEqual(card._filamentBlocked(3, "load"), "Der Einzug meldet eine Störung.");
// 2.7.0b6: after unloading (and freshly inserted) the filament is still at the head sensor
const feeds = states["sensor.u1c_druckerwerte"].attributes.values.filament_feed;
feeds[0] = { ...loaded, state: "unload_finish" };
card.hass = hass();
assert.strictEqual(card._filamentBlocked(0, "unload"), "Schon entladen – das Filament kann herausgezogen werden.");
assert.strictEqual(card._filamentBlocked(0, "load"), "");
feeds[0] = { ...loaded, state: "preload_finish" };
card.hass = hass();
assert.strictEqual(card._filamentBlocked(0, "load"), "");
feeds[0] = loaded;
card.hass = hass();
// 2.2.1: a step that only repeats the state is left out; no Klipper message under it on the camera
states["sensor.u1c_druckerwerte"].attributes.values.machine_state = "shaper_calibrate";
states["sensor.u1c_druckerwerte"].attributes.attrs.machine_state = { action: "shaper_calibrating", head: null, needs_user: false };
card.hass = hass();
assert.strictEqual(card._statusLabel(), "Resonanzmessung");
card._d.message = "Printer is ready";
assert.strictEqual(card._camSub(), "", "keine Unterzeile während Kalibrierung");
states["sensor.u1c_druckerwerte"].attributes.values.machine_state = "xyz_offset_calibrate";
states["sensor.u1c_druckerwerte"].attributes.attrs.machine_state = { action: "wait_nozzle_cooling", head: 1, needs_user: false };
card.hass = hass();
// feeder fault and a step that needs someone at the printer show up as messages
let msgs = [...card._messages().map((m) => m.text)];
assert.deepStrictEqual(msgs, ["Einzug Kopf 4: Störung"]);
states["sensor.u1c_druckerwerte"].attributes.attrs.machine_state = { action: "manual_tuning", head: null, needs_user: true };
states["sensor.u1c_druckerwerte"].attributes.values.machine_state = "screws_tilt_adjust";
card = make("snapmaker-u1-section-card", { show: ["messages"] });
msgs = [...R(card).querySelectorAll(".alert-text")].map((t) => t.textContent);
assert.deepStrictEqual(msgs, ["Am Drucker bestätigen", "Einzug Kopf 4: Störung"]);
assert.strictEqual(card._statusTone(), "warn");
// nothing to report
states["sensor.u1c_druckerwerte"].attributes.values = { machine_state: "idle" };
states["sensor.u1c_druckerwerte"].attributes.attrs = {};
card = make("snapmaker-u1-section-card", { show: ["messages"] });
assert.match(R(card).textContent, /Keine Meldungen/);
assert.ok(!card._machineText(), "idle: no text");
delete states["sensor.u1c_druckerwerte"];

// 5. 2.3: moving by hand, spool fill in the mini card, message history, error texts per language
{
  const calls = [];
  const c = w.document.createElement("snapmaker-u1-card");
  c.setConfig({ type: "custom:snapmaker-u1-card", layout: "scroll", show: ["motion"], controls_lock: "off" });
  w.document.body.appendChild(c);
  c.hass = { ...hass(), callService: async (...a) => { calls.push(a); } };
  const root = R(c);
  assert.strictEqual(root.querySelectorAll("[data-jog]").length, 6, "X/Y/Z buttons");
  root.querySelector('[data-jogstep="1"]').click();
  assert.strictEqual(root.querySelector('[data-jogstep="1"]').getAttribute("aria-pressed"), "true");
  root.querySelector('[data-jog="x"][data-dir="-1"]').click();
  root.querySelector('[data-jogpos="front"]').click();
  assert.deepStrictEqual(JSON.parse(JSON.stringify(calls.map((x) => [x[1], x[2]]))),
    [["move", { axis: "x", distance: -1, config_entry_id: "E1" }], ["move", { position: "front", config_entry_id: "E1" }]]);
}
{
  const c = w.document.createElement("snapmaker-u1-mini-card");
  c.setConfig({ type: "custom:snapmaker-u1-mini-card" });
  w.document.body.appendChild(c);
  c.hass = hass();
  const fills = [...c.shadowRoot.querySelectorAll("svg.spool")].map((x) => x.dataset.fill);
  assert.deepStrictEqual(fills.slice(0, 2), ["65", "10"], "mini card: Spoolman fill");
}
{
  const t = { de: "Kein Filament an der Zufuhr (Kopf 1)", en: "No filament at the feeder (head 1)", fr: "Pas de filament à l'alimentation (tête 1)" };
  add("sensor.u1c_meldungen", "0", { errors: [], log: [{ time: "2026-11-15T10:00:00+00:00", key: "0525-0000-0003", level: 2, message: "", known: true, text: t }] },
    "snapmaker_u1_card", "errors");
  const c = make("snapmaker-u1-card", { layout: "scroll", show: ["system"] });
  const log = R(c).querySelector(".elog");
  assert.ok(log && !log.open, "history folded");
  assert.match(log.textContent, /Letzte Meldungen/);
  assert.match(log.querySelector(".elog-text").textContent, /Kein Filament an der Zufuhr/);
  const fr = { ...hass(), locale: { language: "fr" } };
  c.hass = fr; c._renderKey = null; c._render();
  assert.match(R(c).querySelector(".elog-text").textContent, /Pas de filament/);
  delete states["sensor.u1c_meldungen"];
}

// 6. 2.4 (#16): clock and own buttons (options, off by default), further lights with the light button
{
  let c = make("snapmaker-u1-card", { layout: "scroll", show: ["stage"] });
  assert.ok(!R(c).querySelector(".head-clock"), "no clock by default");
  assert.ok(!R(c).querySelector("[data-ubtn]"), "no own buttons by default");
  const calls = [], actions = [];
  c = w.document.createElement("snapmaker-u1-card");
  c.setConfig({ type: "custom:snapmaker-u1-card", layout: "scroll", show: ["stage"], clock: true, light_entities: ["light.wled"],
    buttons: [{ name: "Home", icon: "mdi:home", tap_action: { action: "navigate", navigation_path: "/dash/main" } },
      { name: "Nur im Druck", show: ["printing"] }, { name: "Fertig", show: ["finished"] }, { name: "B4" }, { name: "zu viel" }] });
  w.document.body.appendChild(c);
  c.hass = { ...hass(), locale: { language: "de", time_format: "24" }, callService: async (...x) => { calls.push(x); } };
  c.addEventListener("hass-action", (e) => actions.push(e.detail));
  assert.match(R(c).querySelector(".head-clock").textContent, /^\d{2}:\d{2}$/, "HH:MM");
  const names = [...R(c).querySelectorAll("[data-ubtn]")].map((b) => b.textContent.trim());
  assert.deepStrictEqual(names, ["Home", "B4"], "standby: not the print-only/finished ones, max 4");
  R(c).querySelector('[data-ubtn="0"]').click();
  assert.strictEqual(actions[0].action, "tap");
  assert.strictEqual(actions[0].config.tap_action.navigation_path, "/dash/main");
  c._toggleLight();
  assert.ok(calls.some((x) => x[0] === "homeassistant" && JSON.stringify(x[2].entity_id) === JSON.stringify(["light.wled"])), "WLED follows");
  states[`sensor.${P}_current_print_state`].state = "printing";
  c.hass = { ...hass(), locale: { language: "de", time_format: "24" } };
  const during = [...R(c).querySelectorAll("[data-ubtn]")].map((b) => b.textContent.trim());
  assert.deepStrictEqual(during, ["Home", "Nur im Druck", "B4"]);
  states[`sensor.${P}_current_print_state`].state = "standby";
}

console.log("BLOCKS OK – section card, order of show, spool fill and turning, usage of the last print");
