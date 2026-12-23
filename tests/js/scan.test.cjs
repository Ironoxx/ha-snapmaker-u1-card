// 2.7 (#43): scan a spool label with the scanner of the Home Assistant app.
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
const spool = (id, name, material = "PLA") => ({ id, name, vendor: "Acme", material, color: "#ff0000", remaining_weight: 500, initial_weight: 1000 });
const SPOOLS = [spool(1, "Rot"), spool(2, "Blau"), spool(3, "Petg", "PETG")];
const slot = (index, extra = {}) => ({ index, loaded: true, type: "PLA", vendor: "Generic", color: "#ff0000", colors: ["#ff0000"], official: false, ...extra });
const sm = { online: true, spools: SPOOLS, slots: { 0: { ...SPOOLS[0], manual: true }, 1: null, 2: null, 3: null }, low: 100, restore: {}, later: [], books: true };
const slots = [slot(0), slot(1), slot(2, { loaded: false, type: "" }), slot(3, { official: true })];
add("sensor.snapmaker_u1_card_filaments", "3", { slots, spoolman: sm, entry_id: "E1" }, "snapmaker_u1_card", "filaments");
add("sensor.snapmaker_u1_card_files", "0", { entry_id: "E1", files: [], version: "x" }, "snapmaker_u1_card", "files");

// The frontend's bus: receiveMessage is a method of the class, as in the real one
const sent = [], received = [], calls = [];
class Bus {
  constructor() { this.config = {}; }
  fireMessage(m) { sent.push(m); }
  receiveMessage(m) { received.push(m); return "answered"; }
}
const bus = new Bus();
let fail = null;
const hass = () => ({
  ...asMachine(states, reg), locale: { language: "de" }, user: { is_admin: true }, auth: { external: bus },
  callService: async (d, s, data) => { calls.push([d, s, data]); if (fail) throw new Error(fail); },
});
const tick = () => new Promise((r) => setTimeout(r, 0));
const scan = (raw) => bus.receiveMessage({ id: 7, type: "command", command: "bar_code/scan_result", payload: { rawValue: raw, format: "qr_code" } });

(async () => {
  const card = w.document.createElement("snapmaker-u1-card");
  card.setConfig({ type: "custom:snapmaker-u1-card" });
  w.document.body.appendChild(card);
  card.hass = hass();
  const R = () => card.shadowRoot;
  const dlg = () => R().querySelector("dialog.u1scan[open]");
  const press = (sel) => dlg().querySelector(sel).click();

  // no scanner (browser): no button; the app's config may arrive later -> the card redraws
  assert.strictEqual(R().querySelectorAll("[data-spoolscan]").length, 0);
  bus.config = { hasBarCodeScanner: 1 };
  card.hass = hass();
  assert.ok(R().querySelector('.heads [data-spoolscan="1"]'), "button on a head");
  assert.ok(R().querySelector('[data-spoolscan=""]'), "button in the Spoolman tab");

  // free head: assigned at once, scanner closed, the frontend still answers the app
  R().querySelector('.heads [data-spoolscan="1"]').click();
  assert.strictEqual(sent.at(-1).type, "bar_code/scan");
  assert.ok(sent.at(-1).payload.title && sent.at(-1).payload.description && sent.at(-1).payload.alternative_option_label);
  // some other label: text in the scanner, it stays open
  assert.strictEqual(scan("https://example.com/42"), "answered");
  assert.strictEqual(sent.at(-1).type, "bar_code/notify");
  assert.ok(card._scanStop);
  assert.strictEqual(scan("http://spoolman.local:7912/spool/show/2"), "answered");
  assert.strictEqual(sent.at(-1).type, "bar_code/close");
  await tick();
  assert.strictEqual(JSON.stringify(calls.at(-1).slice(0, 2)), JSON.stringify(["snapmaker_u1_card", "set_spool"]));
  assert.strictEqual(calls.at(-1)[2].slot, 2);
  assert.strictEqual(calls.at(-1)[2].spool_id, 2);
  assert.ok(!dlg(), "nothing to ask");
  assert.ok(!Object.prototype.hasOwnProperty.call(bus, "receiveMessage"), "bus as before");
  assert.strictEqual(received.length, 2, "every message reached the frontend");
  // a second result of the same scan does nothing
  const n = calls.length; scan("web+spoolman:s-2"); await tick();
  assert.strictEqual(calls.length, n);

  // occupied head: ask first; spool in another head: say so
  card._scanSpool(0); scan("web+spoolman:s-2"); await tick();
  assert.strictEqual(calls.length, n, "not assigned yet");
  assert.match(dlg().textContent, /hat schon Spule #1 Rot/);
  press("[data-scanok]"); await tick();
  assert.strictEqual(calls.length, n + 1);
  assert.ok(!dlg());
  card._scanSpool(1); scan("web+spoolman:s-1");
  assert.match(dlg().textContent, /wird dort gelöst/);
  press("[data-close]");
  // already there: nothing to do
  card._scanSpool(0); scan("web+spoolman:s-1");
  assert.match(dlg().textContent, /schon zugeordnet/);
  assert.ok(!dlg().querySelector("[data-scanok]"));
  press("[data-close]");
  // empty head, RFID tag of another material, unknown spool
  card._scanSpool(2); scan("web+spoolman:s-2");
  assert.match(dlg().textContent, /meldet kein Filament/); press("[data-close]");
  card._scanSpool(3); scan("web+spoolman:s-3");
  assert.match(dlg().textContent, /RFID-Tag.*PLA/); press("[data-close]");
  card._scanSpool(1); scan("web+spoolman:s-99");
  assert.match(dlg().textContent, /#99 gibt es in Spoolman nicht/); press("[data-close]");

  // from the Spoolman tab: choose the head afterwards
  card._scanSpool(null);
  assert.ok(!("alternative_option_label" in sent.at(-1).payload));
  scan("web+spoolman:s-2");
  assert.strictEqual(dlg().querySelectorAll("[data-scanhead]").length, 4);
  press('[data-scanhead="0"]');
  assert.match(dlg().textContent, /wird ersetzt/, "the same questions as on the head");
  press("[data-close]");
  card._scanSpool(null); scan("web+spoolman:s-2");
  press('[data-scanhead="1"]'); await tick();
  assert.strictEqual(calls.at(-1)[2].slot, 2);

  // the integration refuses: its text is shown
  fail = "Spoolman lehnt ab";
  card._scanSpool(1); scan("web+spoolman:s-2"); await tick();
  assert.match(dlg().textContent, /Spoolman lehnt ab/); press("[data-close]");
  fail = null;

  // during a print: ask and say when the printer gets the filament; SpoolLink: not possible
  states[`sensor.${P}_current_print_state`].state = "printing";
  card.hass = hass();
  card._scanSpool(1); scan("web+spoolman:s-2");
  assert.match(dlg().textContent, /erst danach/); assert.ok(dlg().querySelector("[data-scanok]")); press("[data-close]");
  sm.spoollink = true; card.hass = hass();
  card._scanSpool(1); scan("web+spoolman:s-2");
  assert.ok(!dlg().querySelector("[data-scanok]")); press("[data-close]");
  sm.spoollink = false; card.hass = hass();

  // cancelled; "choose from the list" opens the picker; somebody hooked in after us stays
  card._scanSpool(1);
  bus.receiveMessage({ id: 8, type: "command", command: "bar_code/aborted", payload: { reason: "canceled" } });
  assert.ok(!card._scanStop && !dlg());
  card._scanSpool(1);
  bus.receiveMessage({ id: 9, type: "command", command: "bar_code/aborted", payload: { reason: "alternative_options" } });
  assert.ok(R().querySelector("dialog.u1spool[open]"));
  card._scanSpool(1);
  const ours = bus.receiveMessage, later = function (m) { return ours.call(this, m); };
  bus.receiveMessage = later;
  card._scanStop();
  assert.strictEqual(bus.receiveMessage, later);
  assert.strictEqual(bus.receiveMessage({ type: "result" }), "answered");
  delete bus.receiveMessage;

  // waiting filament is shown on the head
  sm.later = [0];
  card.hass = hass();
  assert.match(R().querySelector('.heads [data-spoolpick="0"]').textContent, /folgen nach dem Druck/);
  console.log("scan OK");
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
