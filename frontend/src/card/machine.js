/** Machine controls: bed mesh heatmap, top cover, G-code console and picking/parking heads. */

import { DOMAIN } from "../const.js";
import { copyText, esc, fmtDate, num } from "../format.js";
import { tr } from "../i18n.js";

// Console: entries kept in the card (per browser tab) and sent commands for the arrow keys
const CONSOLE_KEEP = 30;
const COVER_MODES = {
  idle: "Leerlauf", cool: "Kammer kühlen", preheat: "Kammer vorheizen", hot: "Heiße Kammer", unknown: "Unbekannt",
};

/** Signed millimetres with two decimals for the mesh cells ("+0.05", "−0.12"). */
export function meshLabel(v) {
  const r = Math.round(v * 100) / 100;
  if (r === 0) return "0.00";
  return `${r > 0 ? "+" : "−"}${Math.abs(r).toFixed(2)}`;
}

export const MachineMixin = (Base) => class extends Base {
  // ── Bed mesh ─────────────────────────────────────────────────────────────
  _sectionMesh() {
    const m = this._d.mesh;
    return `
      <section class="panel">
        <div class="panel-head">
          <ha-icon icon="mdi:grid"></ha-icon>
          <span class="panel-title">${tr("Bettnivellierung")}</span>
          ${m && m.profile ? `<span class="t-label" style="margin-left:auto">${tr("Profil {p}", { p: esc(m.profile) })}</span>` : ""}
        </div>
        ${m ? `
          <div class="stats">
            ${this._stat(tr("Spanne (mm)"), num(m.range, 3), "", tr("Höchster minus tiefster Messpunkt"))}
            ${this._stat(tr("Tiefster (mm)"), num(m.min, 3))}
            ${this._stat(tr("Höchster (mm)"), num(m.max, 3))}
            ${this._stat(tr("Messpunkte"), `${m.cols} × ${m.rows}`)}
          </div>
          <div class="mesh">${this._meshSvg(m)}</div>
          ${this._meshHistory(m)}`
        : `<div class="t-label">${tr("Kein Höhenprofil geladen. Es entsteht bei einem Druckstart mit Bettnivellierung.")}</div>`}
      </section>`;
  }

  /**
   * 2.7: when the mesh was probed, earlier measurements (spread) and the download of
   * all of them as CSV (spreadsheet) or JSON – from the integration's history.
   */
  _meshHistory(m) {
    const hist = Array.isArray(m.history) ? m.history : [];
    if (!m.measured_at && !hist.length) return "";
    const when = m.measured_at
      ? (m.measured_first ? tr("Geladen seit {t}", { t: fmtDate(m.measured_at) }) : tr("Gemessen {t}", { t: fmtDate(m.measured_at) }))
      : "";
    const older = hist.slice(1);
    return `
      <div class="mesh-foot">
        ${when ? `<span class="t-label">${esc(when)}</span>` : ""}
        <span class="mesh-dl">
          <button type="button" class="tonal" data-meshdl="csv" title="${tr("Alle Messungen als CSV (Tabelle)")}"><ha-icon icon="mdi:download"></ha-icon>CSV</button>
          <button type="button" class="outline" data-meshdl="json" title="${tr("Alle Messungen als JSON")}"><ha-icon icon="mdi:code-json"></ha-icon>JSON</button>
        </span>
      </div>
      ${older.length ? `<details class="mesh-older">
        <summary class="t-label">${tr("Frühere Messungen ({n})", { n: older.length })}</summary>
        <div class="mesh-list">${older.map((e) => `<div class="mesh-row"><span>${esc(e.first ? tr("seit {t}", { t: fmtDate(e.at) }) : fmtDate(e.at))}</span>
          <span class="t-label">${tr("Spanne {v} mm", { v: num(e.range, 3) })}</span></div>`).join("")}</div>
      </details>` : ""}`;
  }

  /** 2.7: download of the stored measurements (signed, absolute for the Android download manager). */
  async _meshDownload(fmt) {
    const entry = this._entryData().config_entry_id;
    if (!entry) return;
    try {
      const url = await this._signed(`/api/${DOMAIN}/mesh/${entry}/${fmt}`);
      const a = document.createElement("a");
      try { a.href = new URL(url, window.location.href).href; } catch (_e) { a.href = url; }
      a.download = `u1-bed-mesh.${fmt}`;
      a.rel = "noopener";
      this.shadowRoot.appendChild(a);
      a.click();
      a.remove();
    } catch (_e) {
      this._toast(tr("Download fehlgeschlagen"));
    }
  }

  /**
   * Heatmap of the probed points. Rows run along Y with the first row at the
   * front (Y min), so the front is drawn at the bottom like looking into the
   * printer. Colour: red above, blue below zero; strength relative to the
   * largest deviation (at least 0.05 mm, so a flat bed stays pale).
   */
  _meshSvg(m) {
    const rows = m.matrix || [];
    if (!rows.length) return "";
    const cols = m.cols || rows[0].length;
    const cell = 34, gap = 2, padL = 4, padB = 16;
    const W = padL + cols * (cell + gap), H = rows.length * (cell + gap) + padB;
    const lim = Math.max(0.05, Math.abs(m.min), Math.abs(m.max));
    // heights in the cells (option mesh_values); above 12 columns they no longer fit
    const labels = this._cfg.mesh_values !== false && cols <= 12;
    const cells = rows.map((row, ri) => row.map((v, ci) => {
      const x = padL + ci * (cell + gap);
      const y = (rows.length - 1 - ri) * (cell + gap);
      const a = Math.min(1, Math.abs(v) / lim);
      const color = v >= 0 ? "#e53935" : "#1e88e5";
      return `<g><title>${esc(`X${ci + 1} Y${ri + 1}: ${meshLabel(v)} mm`)}</title>
        <rect x="${x}" y="${y}" width="${cell}" height="${cell}" rx="4" class="mesh-cell"/>
        <rect x="${x}" y="${y}" width="${cell}" height="${cell}" rx="4" fill="${color}" fill-opacity="${(0.08 + a * 0.8).toFixed(2)}"/>
        ${labels ? `<text x="${x + cell / 2}" y="${y + cell / 2 + 3.5}" text-anchor="middle" class="mesh-val${a > 0.55 ? " strong" : ""}">${meshLabel(v)}</text>` : ""}
      </g>`;
    }).join("")).join("");
    return `<svg viewBox="0 0 ${W} ${H}" class="mesh-svg" role="img" aria-label="${tr("Höhenprofil des Druckbetts")}">
        ${cells}
        <text x="${W / 2}" y="${H - 3}" text-anchor="middle" class="tax">${tr("vorne")}</text>
      </svg>
      <div class="tlegend"><span><i style="background:#1e88e5"></i>${tr("tiefer")}</span><span><i style="background:#e53935"></i>${tr("höher")}</span></div>`;
  }

  // ── Top cover ────────────────────────────────────────────────────────────
  _coverPanel() {
    const c = this._d.cover;
    if (!c) return "";
    return `
      <section class="panel">
        <div class="panel-head">
          <ha-icon icon="mdi:air-filter"></ha-icon>
          <span class="panel-title">Top Cover</span>
          <span class="chip sm" data-su1="cvmode" title="${tr("Modus")}">${esc(this._coverMode(c.mode))}</span>
          ${this._lockBtn()}
        </div>
        <div class="stats">
          ${this._stat(tr("Kammer-Soll"), `<span data-su1="cvtarget">${num(c.desired_temp, 0, "°C")}</span>`)}
          ${this._stat(tr("Umluft (U/min)"), `<span data-su1="cvrpm">${num(c.inner_rpm, 0)}</span>`)}
          ${this._stat(tr("Filter-Laufzeit"), `<span data-su1="cvfilter">${num(c.filter_hours, 1, "h")}</span>`, "",
            tr("Betriebsstunden des Umluftlüfters (Filter)"))}
        </div>
        ${this._ents.coverMode ? `<div class="chip-row cover-modes" data-lockable role="group" aria-label="${tr("Modus")}">
          ${["idle", "cool", "preheat", "hot"].map((m) => `<button type="button" class="chip" data-covermode="${m}"
            aria-pressed="${c.mode === m}">${esc(this._coverMode(m))}</button>`).join("")}</div>` : ""}
        ${this._ents.coverTarget && ["cool", "preheat", "hot"].includes(c.mode) ? this._slider({
          entity: this._ents.coverTarget, label: tr("Kammer-Soll (Top Cover)"), value: c.desired_temp || 0, unit: "°C",
          presets: [35, 45, 55],
        }) : ""}
        ${this._ents.coverExhaust ? this._slider({
          entity: this._ents.coverExhaust, label: tr("Abluftlüfter"), value: c.exhaust, unit: "%", presets: [0, 50, 100],
        }) : ""}
        ${this._ents.coverInner ? this._slider({
          entity: this._ents.coverInner, label: tr("Umluftlüfter"), value: c.inner, unit: "%", presets: [0, 50, 100],
        }) : ""}
        <div class="t-label">${tr("Kühlen: Abluft, bis die Kammer unter dem Sollwert liegt. Vorheizen/Heiß: Umluft hält die Wärme. Während eines Drucks regelt die Firmware die Lüfter je nach Material selbst nach.")}</div>
      </section>`;
  }

  // ── Chamber heater ───────────────────────────────────────────────────────
  _chamberPanel() {
    const c = this._d.chamber;
    if (!c) return "";
    const filterOn = c.filter === true;
    return `
      <section class="panel">
        <div class="panel-head">
          <ha-icon icon="mdi:heat-wave"></ha-icon>
          <span class="panel-title">${tr("Kammerheizung")}</span>
          <span class="chip sm" title="${tr("Gerät")}">${esc(c.label || "")}</span>
          ${this._lockBtn()}
        </div>
        <div class="stats">
          ${this._stat(tr("Kammer"), `<span data-su1="chtemp">${num(c.temperature, 1, "°C")}</span>`)}
          ${this._stat(tr("Soll"), `<span data-su1="chtarget">${c.target ? num(c.target, 0, "°C") : tr("aus")}</span>`)}
          ${this._stat(tr("Heizleistung"), `<span data-su1="chpower">${num(c.power, 0, "%")}</span>`)}
        </div>
        ${this._ents.chamberTarget ? this._slider({
          entity: this._ents.chamberTarget, label: tr("Kammer-Solltemperatur"), value: c.target || 0, unit: "°C",
          presets: [0, 40, 50, 60],
        }) : ""}
        ${this._ents.chamberFilter && c.filter !== null && c.filter !== undefined ? `<div class="switches" data-lockable>
          <button class="${filterOn ? "on" : "outline"}" data-toggle="${esc(this._ents.chamberFilter)}" data-su1="chfilter">
            <ha-icon icon="mdi:air-filter"></ha-icon>${tr("Filter")}</button></div>` : ""}
        <div class="t-label">${tr("Der Slicer setzt die Kammer mit M141/M191. Nie unbeaufsichtigt heizen, Hauptplatine braucht zusätzliche Kühlung (Hinweis von paxx12).")}</div>
      </section>`;
  }

  _coverMode(mode) { return tr(COVER_MODES[mode] || COVER_MODES.unknown); }

  // ── G-code console ───────────────────────────────────────────────────────
  _sectionConsole() {
    const d = this._d;
    // 2.7: the integration takes free G-code from admins only – no console for the others
    if (this._hass && this._hass.user && this._hass.user.is_admin === false) return "";
    return `
      <section class="panel">
        <div class="panel-head">
          <ha-icon icon="mdi:console-line"></ha-icon>
          <span class="panel-title">${tr("G-Code-Konsole")}</span>
          ${this._lockBtn()}
          <button type="button" class="chip sm con-copy" data-concopy="all" title="${tr("Konsole kopieren")}"
                  aria-label="${tr("Konsole kopieren")}" ${this._lockBtn() ? "" : 'style="margin-left:auto"'}>
            <ha-icon icon="mdi:content-copy"></ha-icon><span>${tr("Kopieren")}</span>
          </button>
        </div>
        ${d.active ? `<div class="t-label">${tr("Während des Drucks nur Feineinstellungen: Temperaturen, Lüfter, Geschwindigkeit, Flussrate, Z-Versatz, Licht, Top Cover und Abfragen.")}</div>` : ""}
        <div class="con-log mono" data-conlog aria-live="polite">${this._consoleLog()}</div>
        <form class="con-form" data-conform data-lockable>
          <input name="script" data-conin autocomplete="off" autocapitalize="characters" spellcheck="false"
                 placeholder="${tr("z. B. M105")}" aria-label="G-Code" value="${esc(this._conDraft || "")}" />
          <button type="submit" class="tonal" aria-label="${tr("Senden")}"><ha-icon icon="mdi:send"></ha-icon></button>
        </form>
      </section>`;
  }

  _consoleLog() {
    const log = this._conLog || [];
    if (!log.length) return `<div class="t-label">${tr("Befehl eingeben, Antwort des Druckers erscheint hier.")}</div>`;
    return log.map((e, i) => `
      <div class="con-entry">
        <div class="con-cmd"><span>› ${esc(e.script).replace(/\n/g, "<br>› ")}</span>${e.pending ? "" : `
          <button type="button" class="con-copy1" data-concopy="${i}" title="${tr("Eintrag kopieren")}"
                  aria-label="${tr("Eintrag kopieren")}"><ha-icon icon="mdi:content-copy"></ha-icon></button>`}</div>
        ${e.pending ? `<div class="con-line t-label">${tr("Läuft …")}</div>` : ""}
        ${(e.lines || []).map((l) => `<div class="con-line">${esc(l)}</div>`).join("")}
        ${e.error ? `<div class="con-line con-err">${esc(e.error)}</div>` : ""}
        ${!e.pending && !e.error && !(e.lines || []).length ? `<div class="con-line t-label">ok</div>` : ""}
      </div>`).join("");
  }

  /** Plain text of one console entry: the command(s) with "› ", then the answer. */
  _consoleText(e) {
    const out = String(e.script).split("\n").map((l) => `› ${l}`);
    out.push(...(e.lines || []));
    if (e.error) out.push(e.error);
    return out.join("\n");
  }

  async _copyConsole(which) {
    const log = this._conLog || [];
    const entries = which === "all" ? log : [log[Number(which)]].filter(Boolean);
    const text = entries.map((e) => this._consoleText(e)).join("\n\n");
    if (!text) { this._toast(tr("Konsole ist leer")); return; }
    this._toast(await copyText(text) ? tr("In die Zwischenablage kopiert") : tr("Kopieren nicht möglich"));
  }

  _showConsoleLog() {
    const r = this.shadowRoot && this.shadowRoot.getElementById("u1card");
    const box = r && r.querySelector("[data-conlog]");
    if (!box) return;
    box.innerHTML = this._consoleLog();
    box.scrollTop = box.scrollHeight;
  }

  async _sendConsole(script) {
    const text = String(script || "").trim();
    if (!text) return;
    const hist = this._conHist || (this._conHist = []);
    if (hist[hist.length - 1] !== text) hist.push(text);
    if (hist.length > 50) hist.shift();
    this._conPos = hist.length;
    const entry = { script: text, pending: true, lines: [] };
    const log = this._conLog || (this._conLog = []);
    log.push(entry);
    if (log.length > CONSOLE_KEEP) log.shift();
    this._showConsoleLog();
    try {
      const res = await this._hass.callService(DOMAIN, "send_gcode", { script: text, ...this._entryData() },
        undefined, false, true);
      const out = (res && res.response) || {};
      entry.lines = out.responses || [];
      entry.error = out.ok === false ? out.error || tr("Fehler") : null;
    } catch (err) {
      entry.error = (err && (err.message || err.error)) || String(err);
    }
    entry.pending = false;
    this._showConsoleLog();
  }

  /** Console form, input history (arrow keys) and the draft surviving a rebuild. */
  _wireMachine(r) {
    r.querySelectorAll("[data-meshdl]").forEach((b) => b.addEventListener("click", () => this._meshDownload(b.dataset.meshdl)));
    const form = r.querySelector("[data-conform]");
    if (form) {
      const inp = form.querySelector("[data-conin]");
      form.addEventListener("submit", (e) => {
        e.preventDefault();
        this._touchLock();
        const text = inp.value;
        inp.value = "";
        this._conDraft = "";
        this._sendConsole(text);
      });
      inp.addEventListener("input", () => { this._conDraft = inp.value; this._touchLock(); });
      inp.addEventListener("keydown", (e) => {
        const hist = this._conHist || [];
        if (!hist.length || (e.key !== "ArrowUp" && e.key !== "ArrowDown")) return;
        e.preventDefault();
        const pos = Math.max(0, Math.min(hist.length, (this._conPos ?? hist.length) + (e.key === "ArrowUp" ? -1 : 1)));
        this._conPos = pos;
        inp.value = hist[pos] || "";
        this._conDraft = inp.value;
      });
      const box = r.querySelector("[data-conlog]");
      if (box) box.scrollTop = box.scrollHeight;
    }
    // copy buttons: the whole log in the head, one entry in the log (rebuilt on every answer)
    r.querySelectorAll('[data-concopy="all"]').forEach((b) => b.addEventListener("click", () => this._copyConsole(b.dataset.concopy)));
    const box = r.querySelector("[data-conlog]");
    if (box) box.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest("[data-concopy]");
      if (b && box.contains(b)) this._copyConsole(b.dataset.concopy);
    });
  }

  // ── Picking / parking heads (head dialog) ────────────────────────────────
  /** Block for the head dialog: state on the carriage and the pick/park button. */
  _headChangeBlock(idx, locked) {
    const states = this._d ? this._d.headStates : [];
    if (!states || !states.length) return "";
    const st = states[idx];
    const active = st === "active";
    const text = active ? tr("Auf dem Schlitten") : st === "parked" ? tr("Im Dock") : tr("Status unbekannt");
    return `<div class="t-label head-sub">${tr("Kopfwechsel")}</div>
      <div class="head-change">
        <span class="t-label"><ha-icon icon="${active ? "mdi:arrow-collapse-down" : "mdi:garage-variant"}"></ha-icon>${text}</span>
        <button type="button" class="tonal" data-headchange="${active ? "park" : "pick"}" ${locked ? "disabled" : ""}>
          <ha-icon icon="${active ? "mdi:arrow-collapse-up" : "mdi:arrow-collapse-down"}"></ha-icon>${active ? tr("Ablegen") : tr("Aufnehmen")}
        </button>
      </div>
      <div class="t-label">${tr("Fährt bei Bedarf vorher X/Y an.")}</div>`;
  }

  // ── Loading / unloading filament (head dialog) ──────────────────────────
  /**
   * 2.2: why load/unload of a head is not possible now (same rules as the
   * integration, machine_status.filament_check); "" = possible or unknown.
   */
  _filamentBlocked(idx, action) {
    const f = this._feed(idx);
    // 2.7: TPU, PVA, PEBA – the display does not offer to unload it either
    const soft = action === "unload" && ((this._slots() || [])[idx] || {}).soft
      ? tr("Weiches Filament (z. B. TPU) kann der Drucker nicht automatisch entladen – bitte am Drucker von Hand.") : "";
    if (!f) return soft;
    if (action === "load") {
      if (f.module === false) return tr("Kein Einzug für diesen Kopf erkannt.");
      if (f.error && f.error !== "ok") return tr("Der Einzug meldet eine Störung.");
      if (f.auto === false) return tr("Automatisches Laden ist für diesen Kopf ausgeschaltet.");
      // 2.7.0b6: just inserted or unloaded filament also sits at the head sensor
      if (f.state === "load_finish" || (f.in_head === true && !["preload_finish", "unload_finish"].includes(f.state))) return tr("Im Kopf ist schon Filament.");
      if (f.at_feeder === false) return tr("Am Einzug steckt kein Filament.");
      return "";
    }
    if (f.in_head === false && f.state !== "load_finish") return tr("Im Kopf ist kein Filament.");
    if (f.state === "unload_finish" && (!f.error || f.error === "ok")) return tr("Schon entladen – das Filament kann herausgezogen werden.");
    return soft;
  }

  /** Load / unload buttons; the firmware's own procedure (service filament). */
  _filamentBlock(idx, locked) {
    if (!this._d || !(this._d.headStates || []).length) return "";
    const busy = this._filBusy === idx;
    const why = { load: this._filamentBlocked(idx, "load"), unload: this._filamentBlocked(idx, "unload") };
    const btn = (action, icon, label) => `<button type="button" class="tonal" data-filament="${action}"
          ${locked || busy || why[action] ? "disabled" : ""} title="${esc(why[action] || label)}">
          <ha-icon icon="${icon}"></ha-icon>${label}</button>`;
    const reasons = [...new Set([why.load, why.unload].filter(Boolean))];
    return `<div class="t-label head-sub">${tr("Filament laden / entladen")}</div>
      <div class="head-change">
        ${btn("load", "mdi:tray-arrow-down", tr("Laden"))}
        ${btn("unload", "mdi:tray-arrow-up", tr("Entladen"))}
      </div>
      <div class="t-label">${busy ? tr("Läuft …") : reasons.length ? reasons.map(esc).join(" ") : tr("Wie am Display: Entladen heizt auf die Filamenttemperatur und zieht das Filament zurück, Laden zieht ein eingestecktes Filament ein.")}</div>`;
  }

  async _filament(idx, action) {
    const head = (this._d && this._d.heads[idx]) || { name: `E${idx}` };
    if (action === "unload" && !(await this._confirmAction({
      icon: "mdi:tray-arrow-up", title: tr("{head} entladen?", { head: head.name }),
      text: tr("Der Kopf fährt zur Abwurfposition, heizt auf die Filamenttemperatur und zieht das Filament zurück. Das dauert ein paar Minuten."),
      ok: tr("Entladen"),
    }))) return false;
    this._filBusy = idx;
    this._toast(action === "unload" ? tr("{head}: Entladen läuft …", { head: head.name }) : tr("{head}: Laden läuft …", { head: head.name }));
    let ok = true;
    try {
      await this._hass.callService(DOMAIN, "filament", { head: idx + 1, action, ...this._entryData() }, undefined, false);
    } catch (err) {
      // the integration checks before and after (2.2): its message says what went wrong
      ok = false;
      this._toast((err && (err.message || err.error)) || String(err));
    }
    this._filBusy = null;
    if (ok) this._toast(action === "unload" ? tr("{head} entladen", { head: head.name }) : tr("{head}: Laden fertig", { head: head.name }));
    return ok;
  }

  async _headChange(idx, action, btn) {
    const head = (this._d && this._d.heads[idx]) || { name: `E${idx}` };
    if (btn) { btn.disabled = true; btn.classList.add("busy"); }
    let ok = true;
    try {
      await this._hass.callService(DOMAIN, "tool_change", { head: idx + 1, action, ...this._entryData() }, undefined, false);
    } catch (err) {
      ok = false;
      this._toast((err && (err.message || err.error)) || String(err));
    }
    if (btn) { btn.disabled = false; btn.classList.remove("busy"); }
    if (ok) this._toast(action === "park" ? tr("{head} abgelegt", { head: head.name }) : tr("{head} aufgenommen", { head: head.name }));
    return ok;
  }

  // ── Weighing a spool (head dialog) ───────────────────────────────────────
  _weighForm(spool) {
    const empty = typeof spool.spool_weight === "number" && spool.spool_weight > 0;
    return `<form class="weigh-form" data-weigh>
        <label>${tr("Gewogen")}<span class="weigh-row">
          <input name="weight" type="number" min="0" max="10000" step="1" inputmode="numeric" required
                 placeholder="${empty ? tr("mit Spule") : tr("nur Filament")}" />
          <span class="t-label">g</span>
          <button type="submit" class="tonal"><ha-icon icon="mdi:scale"></ha-icon>${tr("Übernehmen")}</button></span></label>
        ${empty ? `<label class="check"><input type="checkbox" name="gross" checked />${tr("Mit Leerspule gewogen ({g} g werden abgezogen)", { g: Math.round(spool.spool_weight) })}</label>`
          : `<div class="t-label">${tr("Leerspulengewicht fehlt in Spoolman – nur das Filament wiegen.")}</div>`}
        <div class="dlg-error" hidden></div>
      </form>`;
  }

  _wireWeigh(dlg, idx) {
    const form = dlg.querySelector("[data-weigh]");
    if (!form) return;
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const f = new FormData(form);
      const weight = Number(f.get("weight"));
      const gross = !!f.get("gross");
      const err = form.querySelector(".dlg-error");
      try {
        const res = await this._hass.callService(DOMAIN, "weigh_spool",
          { slot: idx + 1, weight, gross, ...this._entryData() }, undefined, false, true);
        const r = (res && res.response) || {};
        dlg.close();
        this._toast(tr("Spule #{id}: {g} g Filament", { id: r.spool_id, g: Math.round(r.remaining_weight) }));
      } catch (ex) {
        err.hidden = false;
        err.textContent = (ex && ex.message) || String(ex);
      }
    });
  }

  // ── Second camera ────────────────────────────────────────────────────────
  _hasCamera2() {
    const id = this._ents && this._ents.camera2;
    const st = id && this._st(id);
    return !!(st && !["unavailable", "unknown"].includes(st.state) && !this._cfg.camera && !this._cfg.printer_image);
  }

  /** Next image on the stage: printer camera -> second (USB) camera -> printer display (display_camera). */
  _switchCamera() {
    const views = ["main", ...(this._hasCamera2() ? ["usb"] : []), ...(this._displayAsCamera() ? ["display"] : [])];
    const cur = this._camDisplay ? "display" : this._camAlt ? "usb" : "main";
    const next = views[(views.indexOf(cur) + 1) % views.length];
    this._camAlt = next === "usb";
    this._camDisplay = next === "display";
    this._stopStream();
    this._ents = null;
    this._resolve();
    this._renderKey = null;
    this._render();
  }
};
