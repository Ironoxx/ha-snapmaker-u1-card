/** Reading Home Assistant state: entities, integration sensors and the data model used for rendering. */

import { MACHINE_NS, SUFFIX } from "../const.js";
import { LANG, tr } from "../i18n.js";

/**
 * 2.7: readable pause reason from print_stats.message (Snapmaker writes e.g.
 * "detected dirty bed" after the bed check at the start). Same keywords as the
 * integration (coordinator/helpers.py PAUSE_REASONS); unknown messages as they are.
 */
const PAUSE_REASONS = [
  [["dirty bed", "clean_bed", "clean bed", "foreign"], "Fremdkörper auf dem Bett"],
  [["spaghetti", "noodle"], "Spaghetti erkannt"],
  [["dirty nozzle"], "Verschmutzte Düse erkannt"],
  [["wraphead"], "Filament um den Druckkopf gewickelt"],
  [["residue"], "Rückstände im Druck"],
  [["runout", "run out"], "Filament leer"],
  [["tangle"], "Filament verheddert"],
  [["plate"], "Druckplatte prüfen"],
];

export function pauseReason(message) {
  const text = String(message || "").trim();
  const low = text.toLowerCase();
  if (!text || ["paused", "pause", "print paused", "unknown", "unavailable", "—"].includes(low)) return "";
  const hit = PAUSE_REASONS.find(([keys]) => keys.some((k) => low.includes(k)));
  return hit ? tr(hit[1]) : text.charAt(0).toUpperCase() + text.slice(1);
}

export const StateMixin = (Base) => class extends Base {
  /**
   * State of an entity. Since 2.0 the integration reads the printer values itself
   * and hands them over in one sensor (``values``/``attrs``, keyed like the
   * Moonraker integration's entities): ``<domain>.<MACHINE_NS>_<key>`` is answered
   * from there only. 2.5.0b3 (#23): no fallback to the Moonraker integration – a
   * missing value (printer off) is simply unknown, never another printer's.
   */
  _st(id) {
    const h = this._hass;
    if (!h || !id) return undefined;
    const dot = id.indexOf(".");
    const pre = `.${this._ents ? this._ents.prefix : MACHINE_NS}_`;
    if (dot > 0 && id.startsWith(pre, dot)) {
      const m = this._machine();
      const key = id.slice(dot + pre.length);
      if (!m || !Object.prototype.hasOwnProperty.call(m.values, key)) return undefined;
      let e = m.cache.get(id);
      if (!e) {
        e = { entity_id: id, state: String(m.values[key]), attributes: { ...(m.attrs[key] || {}) } };
        m.cache.set(id, e);
      }
      return e;
    }
    return h.states[id];
  }

  /** The integration's machine values (null without them, e.g. printer offline). */
  _machine() {
    const id = this._ents && this._ents.machine;
    const st = id && this._hass.states[id];
    const a = st && st.attributes;
    if (!a || !a.values || typeof a.values !== "object") return null;
    // one cache per state object: stable objects between two updates
    if (!this._mach || this._mach.src !== st || this._mach.prefix !== this._ents.prefix) {
      this._mach = { src: st, prefix: this._ents.prefix, pre: `.${this._ents.prefix}_`,
        values: a.values, attrs: a.attrs || {}, entry: a.entry_id, cache: new Map() };
    }
    return this._mach;
  }

  /**
   * 2.2: Snapmaker's machine state (calibration, loading, update …) or null:
   * {main, action, head (0–3|null), needsUser}.
   */
  _machineState() {
    const m = this._machine();
    const main = m && m.values.machine_state;
    if (!main) return null;
    const a = m.attrs.machine_state || {};
    return { main, action: a.action || null, head: Number.isInteger(a.head) ? a.head : null, needsUser: !!a.needs_user };
  }

  /** 2.2: feeder and head sensor per head ({at_feeder, in_head, state, error, auto, module, sensor_on}). */
  _feed(idx) {
    const m = this._machine();
    const f = m && m.values.filament_feed;
    return f && typeof f === "object" ? f[String(idx)] || null : null;
  }

  /** Controls through the integration's machine_command service (the only way since 2.5.0b3). */
  _ownControl() {
    const sv = this._hass && this._hass.services && this._hass.services.snapmaker_u1_card;
    return !!(sv && sv.machine_command && this._machine());
  }

  _machineCommand(action, target, value) {
    const data = { action };
    if (target !== undefined) data.target = target;
    if (value !== undefined) data.value = value;
    const entry = this._machine() && this._machine().entry;
    if (entry) data.config_entry_id = entry;
    return this._hass.callService("snapmaker_u1_card", "machine_command", data);
  }

  _s(id, fb = null) {
    const e = this._st(id);
    if (!e || ["unknown", "unavailable", ""].includes(e.state)) return fb;
    return e.state;
  }

  /** Duration entity in minutes, converted from its unit_of_measurement (fallback: ``unit``). */
  /** 2.6 (#34): next planned pause of the running print (own sensor), or null. */
  _nextPause() {
    const st = this._st(this._ents.nextPause);
    const at = st && Date.parse(st.state);
    if (!at) return null;
    return { at, layer: st.attributes.layer, kind: st.attributes.kind };
  }

  _minutes(id, unit, fb = null) {
    const v = this._n(id, null);
    if (v === null) return fb;
    const st = this._st(id);
    const u = String((st && st.attributes && st.attributes.unit_of_measurement) || unit).toLowerCase();
    const f = { d: 1440, h: 60, min: 1, s: 1 / 60, ms: 1 / 60000 }[u];
    return v * (f === undefined ? ({ h: 60, min: 1, s: 1 / 60 }[unit] || 1) : f);
  }

  _n(id, fb = null) {
    const v = this._s(id, null);
    if (v === null) return fb;
    const f = parseFloat(v);
    return Number.isNaN(f) ? fb : f;
  }

  _p(n) { return `${this._ents ? this._ents.prefix : MACHINE_NS}_${n}`; }

  /** Spoolman data from the integration; null if not configured. */
  _spoolman() {
    const st = this._ents && this._ents.filaments && this._st(this._ents.filaments);
    const sm = st && st.attributes && st.attributes.spoolman;
    return sm && typeof sm === "object" ? sm : null;
  }

  _slotSpool(idx) {
    const sm = this._spoolman();
    return sm && sm.slots ? sm.slots[String(idx)] || null : null;
  }

  /** Four slots from the integration, otherwise null. */
  _slots() {
    const st = this._ents && this._ents.filaments && this._st(this._ents.filaments);
    const s = st && st.attributes && st.attributes.slots;
    return Array.isArray(s) && s.length ? s : null;
  }

  /** Loaded bed mesh from the integration's sensor; null without one. */
  _meshData() {
    const st = this._ents && this._ents.bedMesh && this._st(this._ents.bedMesh);
    const a = st && st.attributes;
    if (!a || !Array.isArray(a.matrix) || !a.matrix.length || ["unknown", "unavailable"].includes(st.state)) return null;
    return { ...a, range: parseFloat(st.state) };
  }

  /** Top cover state; null if none is plugged in (entity missing or unavailable). */
  _coverData() {
    const st = this._ents && this._ents.topCover && this._st(this._ents.topCover);
    if (!st || ["unknown", "unavailable"].includes(st.state)) return null;
    return { mode: st.state, ...st.attributes };
  }

  /** Chamber heater (Panda Breath / DragonBreath); null without one. */
  _chamberData() {
    const st = this._ents && this._ents.chamber && this._st(this._ents.chamber);
    if (!st || st.state === "unavailable") return null;
    const temp = parseFloat(st.state);
    return { ...st.attributes, temperature: Number.isNaN(temp) ? null : temp };
  }

  _collect() {
    if (!this._hass) return;
    const P = (n) => this._p(n);
    const klipper = this._s(`sensor.${P("printer_state")}`, null);

    const slots = this._slots();
    const heads = SUFFIX.map((sfx, i) => {
      const meta = (this._cfg.toolheads && this._cfg.toolheads[i]) || {};
      const slot = slots ? slots[i] : null;
      // Live data from the printer takes precedence; YAML only as a fallback.
      const material = slot
        ? (slot.loaded ? [slot.type, slot.sub_type].filter(Boolean).join(" ") || tr("Unbekannt") : tr("Leer"))
        : meta.material || "—";
      const color = slot
        ? (slot.loaded && slot.color ? slot.color : "var(--u1-outline)")
        : meta.color || "var(--u1-outline)";
      return {
        idx: i,
        sfx,
        name: meta.name || tr("Kopf {n}", { n: i + 1 }),
        material,
        color,
        colors: slot && slot.loaded && slot.colors && slot.colors.length ? slot.colors : [color],
        vendor: slot && slot.loaded ? slot.vendor : null,
        official: !!(slot && slot.official && slot.loaded),
        live: !!slot,
        temp: this._n(`sensor.${P(`extruder${sfx}_temperature`)}`),
        target: this._n(`number.${P(`extruder${sfx}_target`)}`, 0),
        power: this._n(`sensor.${P(`extruder${sfx}_power`)}`, 0),
        fan: this._n(`sensor.${P(`e${i}_nozzle_fan`)}`, 0),
        loaded: slot ? !!slot.loaded : this._s(`binary_sensor.${P(`e${i}_filament`)}`) === "on",
        heater: this._s(`switch.${P(`output_pin_e${i}_heat_sw`)}`),
        mcuLoad: this._n(`sensor.${P(`mcu_e${i}_load`)}`),
        mcuAwake: this._n(`sensor.${P(`mcu_e${i}_awake`)}`),
        targetEntity: `number.${P(`extruder${sfx}_target`)}`,
      };
    });

    // Active head: from the firmware (toolhead.extruder) via the integration,
    // fresher from the layer view (every 5 s). Only without both the old
    // heuristic via the highest target temperature, which is often wrong in
    // multi-colour prints because waiting heads are kept warm.
    const fst = this._ents && this._ents.filaments && this._st(this._ents.filaments);
    const fw = fst && fst.attributes && Number.isInteger(fst.attributes.active_head) ? fst.attributes.active_head : null;
    const live = this._liveHead && Date.now() - this._liveHead.at < 15000 ? this._liveHead.idx : null;
    let active = live !== null ? live : fw !== null ? fw : -1;
    if (active < 0) {
      let best = 0;
      heads.forEach((h, i) => { if (h.target > best) { best = h.target; active = i; } });
    }
    heads.forEach((h, i) => { h.active = i === active; });
    const hot = active >= 0 ? heads[active] : heads[0];

    // The integration's live state (WebSocket) is seconds ahead of the
    // Moonraker integration, which only shows a pause at its next poll.
    const liveState = fst && fst.attributes && fst.attributes.live ? fst.attributes.print_state : null;
    const state = liveState || this._s(`sensor.${P("current_print_state")}`, "standby");

    this._d = {
      online: klipper !== null,
      klipper,
      state,
      printing: state === "printing",
      paused: state === "paused",
      active: state === "printing" || state === "paused",
      idleTimeout: this._s(`sensor.${P("idle_timeout_state")}`, "—"),
      queueState: this._s(`sensor.${P("queue_state")}`, "—"),
      jobsQueued: (this._attr("queue", "jobs") || []).length,
      message:
        this._s(`sensor.${P("current_print_message")}`) ||
        this._s(`sensor.${P("printer_message")}`, ""),
      display: this._s(`sensor.${P("current_display_message")}`, ""),
      // 2.7: why the firmware paused – from the integration (only a message new with the
      // pause), else print_stats.message of the Moonraker integration (never "Printer is ready")
      pauseReason: state === "paused"
        ? pauseReason(fst && fst.attributes && "pause_message" in fst.attributes
          ? fst.attributes.pause_message : this._s(`sensor.${P("current_print_message")}`, ""))
        : "",
      filename: (this._s(`sensor.${P("filename")}`, "") || "").replace(/\.(gcode|3mf)$/i, ""),
      progress: this._n(`sensor.${P("progress")}`, 0),
      // Durations in minutes (fmtMin). The unit comes from the entity: users can
      // change the display unit, and the own sensor (min) differs from Moonraker's (h).
      elapsed: this._minutes(`sensor.${P("print_duration")}`, "min", 0),
      // Remaining/finish time: own sensors (file time profile), else the machine values
      remaining: (() => { const v = this._ents.remaining && this._minutes(this._ents.remaining, "min");
        return v !== null && v !== undefined ? v : this._minutes(`sensor.${P("print_time_left")}`, "h", 0); })(),
      projected: this._minutes(`sensor.${P("print_projected_total_duration")}`, "h", 0),
      slicerLeft: this._minutes(`sensor.${P("slicer_print_time_left_estimate")}`, "h", 0),
      slicerTotal: this._minutes(`sensor.${P("slicer_print_duration_estimate")}`, "h", 0),
      eta: (this._ents.finish && this._s(this._ents.finish)) || this._s(`sensor.${P("print_eta")}`),
      nextPause: this._nextPause(),
      filamentUsed: this._n(`sensor.${P("filament_used")}`, 0),
      layer: this._n(`sensor.${P("current_layer")}`, 0),
      totalLayers: this._n(`sensor.${P("total_layer")}`, 0),
      objectHeight: this._n(`sensor.${P("object_height")}`),
      printSpeed: this._n(`sensor.${P("print_speed")}`, 0),
      // Machine controls of the integration (flow, bed mesh, top cover, head park states)
      flow: this._ents.flow ? this._n(this._ents.flow) : null,
      mesh: this._meshData(),
      cover: this._coverData(),
      chamber: this._chamberData(),
      headStates: (fst && fst.attributes && Array.isArray(fst.attributes.head_states)) ? fst.attributes.head_states : [],

      hot,
      heads,

      bed: this._n(`sensor.${P("bed_temperature")}`, 0),
      bedTarget: this._n(`number.${P("bed_target")}`, 0),
      bedPower: this._n(`sensor.${P("bed_power")}`, 0),
      cavity: this._n(`sensor.${P("cavity_temp")}`),
      cavityFan: this._n(`sensor.${P("cavity_fan")}`, 0),
      powerFan: this._n(`sensor.${P("power_fan")}`, 0),

      posX: this._n(`sensor.${P("toolhead_position_x")}`),
      posY: this._n(`sensor.${P("toolhead_position_y")}`),
      posZ: this._n(`sensor.${P("toolhead_position_z")}`),
      stepX: this._n(`sensor.${P("stepper_x_temp")}`),
      stepY: this._n(`sensor.${P("stepper_y_temp")}`),

      speedFactor: this._n(`number.${P("speed_factor")}`, 100),
      partFan: this._n(`number.${P("fan_speed")}`, 0),
      cavityFanSet: this._n(`number.${P("cavity_fan_speed")}`, 0),

      mcuLoad: this._n(`sensor.${P("mcu_load")}`),
      mcuAwake: this._n(`sensor.${P("mcu_awake")}`),
      memory: this._n(`sensor.${P("memory_used")}`),
      cpuTemp: this._n(`sensor.${P("cpu_temp")}`),
      // 2.3 (paxx12): WLAN signal and eMMC wear
      wifi: this._n(`sensor.${P("wifi_signal")}`),
      emmc: this._n(`sensor.${P("emmc_life_used")}`),
      sysLoad: this._n(`sensor.${P("system_load")}`),

      totalsJobs: this._n(`sensor.${P("totals_jobs")}`, 0),
      totalsTime: this._s(`sensor.${P("totals_print_time")}`, "—"),
      longest: this._s(`sensor.${P("longest_print")}`, "—"),
      totalsFilament: this._n(`sensor.${P("totals_filament_used")}`, 0),

      light: this._s(`light.${this._p("led_cavity_led")}`) === "on",
      lightReal: this._s(`light.${this._p("led_cavity_led")}`) === "on",
      lightBri: (this._st(`light.${this._p("led_cavity_led")}`) || {}).attributes?.brightness ?? 0,
      network: this._cfg.network_tracker ? this._s(this._cfg.network_tracker) : null,
      files: this._files(),
      tc: this._toolChanges(),
      power: this._power(),
      usage: this._usage(),
      history: this._historyList(),
      timelapses: this._timelapseList(),
      queue: this._attr("queue", "jobs"),
      stats: this._statsData(),
      maint: this._attr("maintenance", "items"),
      backup: (() => { const st = this._ents && this._ents.maintenance && this._st(this._ents.maintenance);
        return (st && st.attributes && st.attributes.config_backup) || null; })(),
      errors: this._attr("errors", "errors") || [],
      errorLog: this._attr("errors", "log") || [],
    };
  }

  /** List attribute of one of our sensors; null if the sensor does not exist. */
  _attr(key, name) {
    const st = this._ents && this._ents[key] && this._st(this._ents[key]);
    const v = st && st.attributes && st.attributes[name];
    return Array.isArray(v) ? v : null;
  }

  _statsData() {
    const st = this._ents && this._ents.statistics && this._st(this._ents.statistics);
    const a = st && st.attributes;
    if (!a || !Array.isArray(a.months) || !a.months.length) return null;
    return { months: a.months, totals: a.totals || {}, top: a.top_files || [], hours: parseFloat(st.state),
      materials: a.materials || [], colors: a.colors || [],
      // 2.5: per year, kept by the integration when the printer's history is cleared
      materialYears: a.material_years && typeof a.material_years === "object" ? a.material_years : {} };
  }

  _errText(e) {
    // 2.3: the integration sends de/en/es/fr/it/nl/pt/tr; others English
    const key = e.text && e.text[LANG] ? LANG : "en";
    let t = (e.text && e.text[key]) || e.message || "";
    if (!e.known && e.message) t = `${t}: ${e.message}`;
    return t;
  }

  /** The integration's power switch (options) incl. power draw. */
  _power() {
    const id = this._ents && this._ents.power;
    const st = id && this._st(id);
    if (!st) return null;
    const a = st.attributes || {};
    return {
      entity: id,
      on: st.state === "on",
      available: st.state !== "unavailable" && st.state !== "unknown",
      shuttingDown: !!a.shutting_down,
      poweringOn: !!a.powering_on,
      autoOn: !!a.auto_on,
      autoOffPending: !!a.auto_off_pending,
      watts: a.power_sensor ? this._n(a.power_sensor) : null,
      hasEnergy: !!a.energy_sensor,
    };
  }

  /** Consumption and cost of the running or last print. */
  _usage() {
    const e = this._ents || {};
    const en = e.energyPrint && this._st(e.energyPrint);
    const co = e.costPrint && this._st(e.costPrint);
    if (!en && !co) return null;
    const val = (st) => (st && !Number.isNaN(parseFloat(st.state)) ? parseFloat(st.state) : null);
    const a = ((en || co).attributes) || {};
    return {
      energy: val(en),
      cost: val(co),
      inProgress: !!a.in_progress,
      result: a.result || null,
      hasEnergy: !!en,
      hasCost: !!co,
      currency: (co && co.attributes.unit_of_measurement) || "€",
    };
  }

  _historyList() {
    const st = this._ents && this._ents.history && this._st(this._ents.history);
    const list = st && st.attributes && st.attributes.prints;
    return Array.isArray(list) ? list : null;
  }

  _timelapseList() {
    const st = this._ents && this._ents.timelapses && this._st(this._ents.timelapses);
    const a = st && st.attributes;
    if (!a || !Array.isArray(a.videos)) return null;
    return { videos: a.videos, url: a.url, playable: a.playable !== false, archive: a.archive || null, entry_id: a.entry_id || null };
  }

  /** Tool changes from the integration's sensors; null without firmware counters. */
  _toolChanges() {
    const e = this._ents || {};
    const tot = e.toolChanges && this._st(e.toolChanges);
    if (!tot || !/^\d+$/.test(tot.state)) return null;
    const pr = e.toolChangesPrint && this._st(e.toolChangesPrint);
    const pa = (pr && pr.attributes) || {};
    const heads = Array.isArray(tot.attributes.heads) ? tot.attributes.heads : [];
    const threshold = tot.attributes.maintenance_threshold || null;
    const since = heads.length ? Math.max(...heads.map((h) => h.since_maintenance || 0)) : null;
    return {
      total: Number(tot.state),
      heads,
      threshold,
      since,
      print: pr && /^\d+$/.test(pr.state) ? Number(pr.state) : null,
      inProgress: !!pa.in_progress,
      file: pa.file || null,
      result: pa.result || null,
    };
  }

  /** The file list comes from a sensor attribute, not from a fetch,
   *  so this part also stays on the HA connection. */
  _files() {
    const st = this._ents && this._ents.files && this._st(this._ents.files);
    const raw = st && st.attributes && st.attributes.files;
    if (!Array.isArray(raw)) return null;
    return raw
      .filter((f) => f && f.path)
      .slice(0, this._cfg.files_limit || 12);
  }
};
