// 2.7: load/unload several heads in one go – selection, TPU, progress, stop.
const fs = require("fs");
const path = require("path");
const assert = require("assert");
const { JSDOM } = require("jsdom");
const { asMachine } = require("./machine-fixture.cjs");

const src = fs.readFileSync(path.join(__dirname, "../../custom_components/snapmaker_u1_card/frontend/snapmaker-u1-card.js"), "utf8");
const dom = new JSDOM(`<!doctype html><body></body>`, { url: "http://ha.local/", runScripts: "outside-only", pretendToBeVisual: true });
const w = dom.window;
w.HTMLCanvasElement.prototype.getContext = () => null;
w.setInterval = () => 0;
w.HTMLDialogElement.prototype.showModal = function () { this.setAttribute("open", ""); };
w.HTMLDialogElement.prototype.close = function () { this.removeAttribute("open"); };
w.eval(src);

const P = "snapmaker_u1";
const reg = {}, states = {};
const add = (id, state, attrs = {}, platform = "moonraker", tk) => {
  states[id] = { entity_id: id, state, attributes: attrs };
  reg[id] = { entity_id: id, platform, translation_key: tk };
};
add(`sensor.${P}_printer_state`, "ready");
add(`sensor.${P}_current_print_state`, "standby");
const slot = (index, extra = {}) => ({ index, loaded: true, type: "PLA", vendor: "Generic", color: "#ff0000", colors: ["#ff0000"], official: false, soft: false, ...extra });
const FIL = "sensor.snapmaker_u1_card_filaments";
add(FIL, "3", { slots: [slot(0), slot(1, { type: "TPU", soft: true }), slot(2, { loaded: false, type: "" }), slot(3)],
  head_states: ["parked", "parked", "parked", "parked"], live: true, entry_id: "E1", filament_job: null }, "snapmaker_u1_card", "filaments");
add("sensor.snapmaker_u1_card_files", "0", { entry_id: "E1", files: [], version: "x" }, "snapmaker_u1_card", "files");
const loaded = { module: true, at_feeder: true, auto: true, state: "load_finish", error: "ok", in_head: true, sensor_on: true };
const empty = { module: true, at_feeder: false, auto: true, state: "wait_insert", error: "ok", in_head: false, sensor_on: true };
add("sensor.u1_values", "ready", { entry_id: "E1", values: { print_state: "standby", filament_feed: { 0: loaded, 1: loaded, 2: empty, 3: loaded } }, attrs: {} }, "snapmaker_u1_card", "machine");

const calls = [];
let finish = null, refuse = null;
const hass = () => ({
  ...asMachine(states, reg), locale: { language: "de" }, user: { is_admin: true },
  callService: (d, s, data) => {
    calls.push([d, s, JSON.parse(JSON.stringify(data))]);
    if (refuse) return Promise.reject(new Error(refuse));
    return data.heads ? new Promise((ok, no) => { finish = (err) => (err ? no(new Error(err)) : ok()); }) : Promise.resolve();
  },
});
const tick = () => new Promise((r) => setTimeout(r, 0));

(async () => {
  const card = w.document.createElement("snapmaker-u1-card");
  card.setConfig({ type: "custom:snapmaker-u1-card" });
  w.document.body.appendChild(card);
  const toasts = [];
  card.addEventListener("hass-notification", (e) => toasts.push(e.detail.message));
  const update = (job, extra = {}) => {
    states[FIL] = { ...states[FIL], attributes: { ...states[FIL].attributes, filament_job: job, ...extra } };
    card.hass = hass();
  };
  card.hass = hass();
  const R = () => card.shadowRoot;
  const open = (a) => R().querySelector(`[data-filbatch="${a}"]`).click();
  const D = () => R().querySelector("dialog.u1fil[open]");
  const box = (i) => D().querySelector(`[data-filhead="${i}"]`);
  const set = (i, on) => { const b = box(i); b.checked = on; b.dispatchEvent(new w.Event("change")); };

  // unload: what works is preselected, TPU and the empty head are off with their reason
  open("unload");
  assert.deepStrictEqual([0, 1, 2, 3].map((i) => box(i).checked), [true, false, false, true]);
  assert.deepStrictEqual([0, 1, 2, 3].map((i) => box(i).disabled), [false, true, true, false]);
  assert.match(D().querySelector('[data-filrow="1"]').textContent, /TPU/);
  assert.match(D().querySelector('[data-filrow="2"]').textContent, /Im Kopf ist kein Filament/);
  assert.match(D().querySelector("[data-filstart]").textContent, /Entladen \(2\)/);
  // none / all
  D().querySelector("[data-filall]").click();
  assert.ok(D().querySelector("[data-filstart]").disabled && ![0, 3].some((i) => box(i).checked));
  D().querySelector("[data-filall]").click();
  assert.ok(box(0).checked && box(3).checked && !box(1).checked, "all = all that work");
  // an update in between keeps the choice
  set(0, false);
  update(null, { map_table: [1] });
  assert.ok(!box(0).checked && box(3).checked);
  set(0, true);

  // start: one call with both heads; progress comes from the integration
  D().querySelector("[data-filstart]").click();
  assert.deepStrictEqual(calls.at(-1), ["snapmaker_u1_card", "filament", { heads: [1, 4], action: "unload", config_entry_id: "E1" }]);
  assert.ok(D().querySelector("[data-filstart]").disabled, "not twice");
  const job = (a, b, more = {}) => ({ action: "unload", started: 100, running: true, stopping: false, error: null,
    heads: [{ head: 0, state: a, reason: null }, { head: 3, state: b, reason: null }], ...more });
  update(job("running", "waiting"));
  assert.strictEqual(D().querySelectorAll(".fil-row").length, 2);
  assert.strictEqual(D().querySelector('[data-filrow="0"]').dataset.state, "running");
  assert.match(R().querySelector("[data-filbatch]").textContent, /Entladen läuft/);
  // stop after this head
  D().querySelector("[data-filstop]").click();
  assert.deepStrictEqual(calls.at(-1)[2], { action: "stop", config_entry_id: "E1" });
  update(job("running", "waiting", { stopping: true }));
  assert.ok(D().querySelector("[data-filstop]").disabled);
  // closed and opened again: the running job, not a new choice
  D().querySelector("[data-close]").click();
  open("unload");
  assert.ok(D().querySelector("[data-filstop]") && !D().querySelector("[data-filstart]"));
  update(job("done", "stopped", { running: false }));
  finish();
  await tick();
  assert.match(D().textContent, /fertig/);
  assert.match(D().textContent, /nicht ausgeführt/);
  assert.ok(!D().querySelector("[data-filstop]"));
  D().querySelector("[data-close]").click();

  // opened later: a fresh choice, the old result is gone; loading takes TPU, but not what is loaded
  open("load");
  assert.ok([0, 1, 2, 3].every((i) => box(i).disabled) && D().querySelector("[data-filstart]").disabled);
  D().querySelector("[data-close]").click();

  // refused before it started: the message in the dialog, still selectable
  open("unload");
  refuse = "Nein";
  D().querySelector("[data-filstart]").click();
  await tick();
  assert.match(D().querySelector('.dlg-note[data-tone="error"]').textContent, /Nein/);
  assert.ok(!D().querySelector("[data-filstart]").disabled);
  refuse = null;
  // error in the middle, dialog closed: message as a toast
  D().querySelector("[data-filstart]").click();
  update(job("error", "stopped", { started: 200, running: false, error: "Kopf 1: klemmt" }));
  assert.match(D().textContent, /klemmt/);
  D().querySelector("[data-close]").click();
  finish("Kopf 1: klemmt");
  await tick();
  assert.match(toasts.at(-1), /klemmt/);

  // head dialog: TPU cannot be unloaded there either
  card._openHeadInfo(1);
  assert.ok(R().querySelector('dialog.u1head [data-filament="unload"]').disabled);
  R().querySelector("dialog.u1head").close();

  // during a print: buttons off
  states[`sensor.${P}_current_print_state`].state = "printing";
  states["sensor.u1_values"].attributes.values.print_state = "printing";
  update(null, { print_state: "printing" });
  assert.ok([...R().querySelectorAll("[data-filbatch]")].every((b) => b.disabled));
  console.log("filament OK");
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
