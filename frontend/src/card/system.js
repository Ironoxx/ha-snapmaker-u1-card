/** System tab: diagnostics, self test, maintenance and config backup. */

import { CARD_VERSION, DOMAIN, MAINT_LABELS, maintGuideUrl } from "../const.js";
import { esc, fmtDate, fmtInt, fmtMoney, num } from "../format.js";
import { LANG, tr } from "../i18n.js";

export const SystemMixin = (Base) => class extends Base {
  _sectionSystem() {
    const d = this._d;
    // Same formulas as Mainsail/Fluidd (Moonraker integration): small values are normal.
    const mcuTip = tr("Last: längste Aufgabe des Controllers (Mittel + 3 σ) im Verhältnis zu 2,5 ms. Ab etwa 100 % meldet Klipper 'Timer too close'. Wach: Anteil der Zeit, in der der Controller rechnet statt zu schlafen. Einstellige Werte sind normal.");
    const heads = d.heads.map((h) =>
      this._row(`MCU ${h.name}`,
        `<span data-su1="mcu:${h.idx}">${num(h.mcuLoad, 2, "%")} / ${num(h.mcuAwake, 2, "%")}</span>`, null, mcuTip)
    ).join("");
    return `
      <section class="panel">
        <details ${this._cfg.compact ? "" : "open"}>
          <summary>
            <ha-icon icon="mdi:chip"></ha-icon>
            <span style="flex:1">${tr("System &amp; Diagnose")}</span>
            <ha-icon class="caret" icon="mdi:chevron-down"></ha-icon>
          </summary>
          <div class="body rows">
            ${this._ents.firmware ? this._row(tr("Firmware"), `<span data-su1="fw">${this._fwText()}</span>`, this._ents.firmware) : ""}
            ${this._ents.live ? this._row(tr("Live-Verbindung"), `<span data-su1="live">${this._liveText()}</span>`, this._ents.live) : ""}
            ${this._ents.camera ? this._row(tr("Kamerabild"), `<span data-su1="camway">${esc(this._camWayText())}</span>`, null, tr("Wie das Kamerabild auf diesem Gerät zuletzt ankam. Reißt WebRTC öfter ab, liegt es meist am WLAN oder am Kameradienst des Druckers.")) : ""}
            ${this._row("Klipper", `<span data-su1="klipper">${esc(d.klipper || "—")}</span>`, this._ents.machine)}
            ${this._row(tr("Meldung"), `<span data-su1="msg" style="font-family:var(--u1-font)">${esc(d.message || "—")}</span>`)}
            ${this._row(tr("Idle-Status"), `<span data-su1="idle">${esc(d.idleTimeout)}</span>`)}
            ${this._row(tr("MCU Host (Last / Wach)"), `<span data-su1="mcuhost">${num(d.mcuLoad, 2, "%")} / ${num(d.mcuAwake, 2, "%")}</span>`, null, mcuTip)}
            ${heads}
            ${d.cpuTemp !== null ? this._row(tr("CPU-Temperatur"), `<span data-su1="cputemp">${num(d.cpuTemp, 1, "°C")}</span>`, null, tr("Temperatur des Rechners im Drucker (Moonraker).")) : ""}
            ${d.wifi !== null ? this._row(tr("WLAN-Signal"), `<span data-su1="wifi">${num(d.wifi, 0, "dBm")}</span>`, null, tr("Signalstärke am Drucker (paxx12): über −60 dBm gut, unter −75 dBm schwach.")) : ""}
            ${d.emmc !== null ? this._row(tr("eMMC-Verschleiß"), `<span data-su1="emmc">${num(d.emmc, 0, "%")}</span>`, null, tr("Verbrauchte Lebensdauer des internen Speichers (paxx12), in 10-%-Schritten.")) : ""}
            ${this._row(tr("Arbeitsspeicher"), `<span data-su1="mem">${num(d.memory, 1, "%")}</span>`, null, tr("Belegter Arbeitsspeicher des Druckerrechners (ohne Puffer und Cache)."))}
            <div class="row" title="${tr("Load Average über 1 Minute: im Mittel laufende oder wartende Prozesse. Liegt der Wert unter der Zahl der Kerne, ist der Drucker nicht ausgelastet.")}">
              <span class="k">${tr("Systemlast (Ø 1 min)")}</span><span class="v" data-su1="sys">${this._loadText()}</span></div>
            ${d.stepX !== null ? this._row(tr("Stepper X"), `<span data-su1="stepx">${num(d.stepX, 1, "°C")}</span>`) : ""}
            ${d.stepY !== null ? this._row(tr("Stepper Y"), `<span data-su1="stepy">${num(d.stepY, 1, "°C")}</span>`) : ""}
            ${this._printerSettingsHtml()}
            ${this._errorLogHtml()}
            ${this._liveNotifyHtml()}
            <div class="selftest-wrap">
              <div class="chip-row" style="justify-content:flex-start">
                <button class="tonal" data-act="selftest"><ha-icon icon="mdi:stethoscope"></ha-icon>${tr("Selbsttest")}</button>
                ${this._settingsButtonHtml()}
              </div>
              <div class="selftest" data-selftest>${this._selfTestHtml()}</div>
            </div>
            <div class="t-label" style="padding-top:6px">${tr("MCU-Last und -Wachzeit sind wie in Mainsail berechnet; einstellige Werte sind normal, kritisch wird die Last erst gegen 100 %.")}</div>
          </div>
        </details>
      </section>`;
  }

  /** Firmware preferences (stored on the printer); only those the firmware reports. */
  _printerSettingsHtml() {
    const p = this._prefs();
    const items = [
      ["auto_replenish", tr("Filament automatisch nachfüllen"), tr("Läuft eine Spule leer, druckt ein Kopf mit gleichem Material weiter.")],
      ["replenish_ignore_color", tr("Nachfüllen ohne Farbprüfung"), tr("Auch ein Kopf mit anderer Farbe darf übernehmen.")],
      ["entangle_detect", tr("Verhedderungs-Erkennung"), tr("Pausiert, wenn sich das Filament verhakt.")],
      ["end_led_off", tr("Licht aus nach dem Druck"), ""],
    ].filter(([k]) => p[k] !== null && p[k] !== undefined);
    if (!items.length) return "";
    const off = !this._d.online;
    const rows = items.map(([k, label, hint]) => `<div class="row"${hint ? ` title="${esc(hint)}"` : ""}>
        <span class="k">${label}</span>
        <span class="v"><button type="button" class="chip" data-prefset="${k}" aria-pressed="${p[k] ? "true" : "false"}"${off ? " disabled" : ""}>${p[k] ? tr("An") : tr("Aus")}</button></span></div>`).join("");
    const sen = p.entangle_detect && p.entangle_sensitivity ? `<div class="row"><span class="k">${tr("Empfindlichkeit")}</span>
        <span class="v chip-row">${[["low", tr("Niedrig")], ["medium", tr("Mittel")], ["high", tr("Hoch")]].map(([v, l]) =>
          `<button type="button" class="chip ${p.entangle_sensitivity === v ? "sel" : ""}" data-prefsen="${v}"${off ? " disabled" : ""}>${l}</button>`).join("")}</span></div>` : "";
    return `<div class="t-label" style="padding-top:8px">${tr("Druckereinstellungen")}</div>${rows}${sen}${this._defectHtml(p, off)}`;
  }

  /**
   * 2.5.0b3 (#22): the camera's AI detection (defect_detection) next to the entangle detection –
   * main switch, then spaghetti / dirty bed / residue with low | high. Only on firmware that
   * reports it. The nozzle check cannot be switched by command: shown, not switchable.
   */
  _defectHtml(p, off) {
    if (p.defect_detection === null || p.defect_detection === undefined) return "";
    const chip = (key, on) => `<button type="button" class="chip" data-prefset="${key}" aria-pressed="${on ? "true" : "false"}"${off ? " disabled" : ""}>${on ? tr("An") : tr("Aus")}</button>`;
    const main = `<div class="row" title="${esc(tr("Die Kamera prüft den Druck und pausiert bei einem Fehler (z. B. Spaghetti). Anders als die Verhedderungs-Erkennung, die den Filamentweg überwacht."))}">
        <span class="k defect-k">${tr("KI-Kamera-Erkennung")}<small class="t-label" style="display:block">${tr("Kamera prüft den Druck – nicht der Filamentweg")}</small></span>
        <span class="v">${chip("defect_detection", p.defect_detection)}</span></div>`;
    if (!p.defect_detection) return main;
    const kinds = [["noodle", tr("Spaghetti")], ["clean_bed", tr("Fremdkörper auf dem Bett")], ["residue", tr("Rückstände im Druck")]]
      .filter(([k]) => p[`defect_${k}`] !== null && p[`defect_${k}`] !== undefined);
    const rows = kinds.map(([k, label]) => {
      const on = p[`defect_${k}`];
      const sen = p[`defect_${k}_sensitivity`];
      const sens = on && sen ? [["low", tr("Niedrig")], ["high", tr("Hoch")]].map(([v, l]) =>
        `<button type="button" class="chip ${sen === v ? "sel" : ""}" data-defectsen="${k}" data-value="${v}"${off ? " disabled" : ""}>${l}</button>`).join("") : "";
      // same row shape as the entangle sensitivity: chips in one chip row, on/off last
      return `<div class="row defect-row"><span class="k">${label}</span><span class="v chip-row">${sens}${chip(`defect_${k}`, on)}</span></div>`;
    }).join("");
    const nozzle = p.defect_nozzle === null || p.defect_nozzle === undefined ? ""
      : `<div class="row" title="${esc(tr("Lässt sich nur am Display des Druckers schalten."))}"><span class="k">${tr("Düse")}</span>
          <span class="v t-label">${p.defect_nozzle ? tr("An") : tr("Aus")} · ${tr("nur am Drucker")}</span></div>`;
    return main + rows + nozzle;
  }

  /** Switch for the ongoing progress notification (integration, Android phones). */
  _liveNotifyHtml() {
    const st = this._st(this._ents && this._ents.liveNotify);
    if (!st) return "";
    const on = st.state === "on";
    const a = st.attributes || {};
    const targets = (a.targets || []).length;
    const hint = targets
      ? tr("Fortschrittsbalken und Countdown in der Benachrichtigungsleiste. Heute {n} von {b} Updates.", { n: a.sent_today || 0, b: a.budget || 0 })
      : tr("Kein Android-Handy unter den Benachrichtigungszielen der Integration.");
    return `<div class="t-label" style="padding-top:8px">${tr("Benachrichtigungen")}</div>
      <div class="row" title="${esc(hint)}">
        <span class="k">${tr("Fortschritt aufs Handy")}<small class="t-label" style="display:block">${esc(hint)}</small></span>
        <span class="v"><button type="button" class="chip" data-livenotify aria-pressed="${on}"${targets ? "" : " disabled"}>${on ? tr("An") : tr("Aus")}</button></span></div>`;
  }

  /** 2.3: the last firmware messages (newest first), folded. */
  _errorLogHtml() {
    const log = (this._d && this._d.errorLog) || [];
    if (!log.length) return "";
    const items = log.map((e) => `<li class="elog-item" data-level="${e.level >= 3 ? "error" : "warn"}" title="${esc(`${e.key}${e.message ? ` · ${e.message}` : ""}`)}">
        <span class="elog-time t-label">${esc(fmtDate(e.time))}</span><span class="elog-text">${esc(this._errText(e))}</span></li>`).join("");
    return `<details class="elog">
        <summary><ha-icon icon="mdi:history"></ha-icon><span>${tr("Letzte Meldungen")}</span>
          <span class="t-label obj-count">${log.length}</span><ha-icon class="caret" icon="mdi:chevron-down"></ha-icon></summary>
        <ul class="elog-list">${items}</ul>
      </details>`;
  }

  _fwText() {
    const st = this._st(this._ents && this._ents.firmware);
    if (!st || st.state === "unavailable" || st.state === "unknown") return "—";
    const a = st.attributes || {};
    // 2.2: paxx12 Extended Firmware: its own version, the Snapmaker base in small print
    const paxx = a.variant === "paxx12";
    // 2.7: Bespok3d sits on top of the firmware (also of paxx12), so both can show
    const name = (paxx ? `<span class="fw-variant">paxx12</span> ` : "")
      + (a.bespok3d ? `<span class="fw-variant">Bespok3d</span> ` : "");
    // short form in the row: "2.0.0-paxx12-24" (build hash in the entity)
    const short = (v) => esc(String(v || "?").replace(/-[0-9a-f]{6,}$/i, ""));
    const base = paxx && a.paxx_version && a.base ? ` <span class="t-label">(${tr("Basis")} ${esc(String(a.base).split("_")[0])})</span>` : "";
    if (st.state === "on" && a.latest_version) {
      return `${name}${short(a.installed_version)} <span style="color:var(--u1-warn)">→ ${short(a.latest_version)} ${tr("verfügbar")}</span>${base}`;
    }
    return `${name}${short(a.installed_version)} · ${tr("aktuell")}${base}`;
  }

  _selfTestHtml() {
    const t = this._selftest;
    if (!t) return "";
    if (t.busy) return `<div class="t-label">${tr("Prüfe …")}</div>`;
    if (t.error) return `<div class="t-label" style="color:var(--u1-error)">${esc(t.error)}</div>`;
    const icon = (ok) => (ok === true ? `<b style="color:var(--u1-ok)">✓</b>` : ok === false ? `<b style="color:var(--u1-error)">✗</b>` : `<b style="color:var(--u1-warn)">!</b>`);
    return (t.checks || []).map((c) => `<div class="st">${icon(c.ok)}<span>${esc(c.detail)}</span></div>`).join("");
  }

  async _runSelfTest() {
    const box = () => this.shadowRoot.querySelector("[data-selftest]");
    this._selftest = { busy: true };
    if (box()) box().innerHTML = this._selfTestHtml();
    try {
      const res = await this._hass.callService(DOMAIN, "self_test", { ...this._entryData(), language: LANG }, undefined, false, true);
      this._selftest = (res && res.response) || { error: tr("Keine Antwort") };
      // 2.4: the card in this browser against the integration's version
      const integ = this._st(this._ents.files)?.attributes.version;
      if (this._selftest.checks && integ) {
        const same = integ === CARD_VERSION;
        this._selftest.checks.push({ key: "card_version", ok: same ? true : false,
          detail: same ? tr("Karte im Browser ist aktuell ({v})", { v: CARD_VERSION })
            : tr("Browser hat noch Karte {old}, Integration ist {new} – Dashboard neu laden (Strg+F5 bzw. App-Cache leeren)", { old: CARD_VERSION, new: integ }) });
        if (!same) this._selftest.ok = false;
      }
    } catch (err) {
      this._selftest = { error: (err && (err.message || err.error)) || String(err) };
    }
    if (box()) box().innerHTML = this._selfTestHtml();
  }

  /** Live subscription to Moonraker: connected since ... or disconnected (polling every x s). */
  _liveText() {
    const st = this._st(this._ents && this._ents.live);
    if (!st || st.state === "unavailable" || st.state === "unknown") return "—";
    const a = st.attributes || {};
    if (st.state === "on") {
      return `<span style="color:var(--u1-ok)">●</span> ${tr("verbunden")}${a.connected_since ? ` · ${tr("seit")} ${esc(fmtDate(a.connected_since))}` : ""}`;
    }
    const sec = a.poll_interval_s ? Math.round(a.poll_interval_s) : 10;
    return `<span style="color:var(--u1-warn)">●</span> ${tr("getrennt · Abfrage alle {n} s", { n: sec })}`;
  }

  _sectionStats() {
    const d = this._d;
    return `
      <section class="panel">
        <details ${this._cfg.compact ? "" : "open"}>
          <summary>
            <ha-icon icon="mdi:chart-box"></ha-icon>
            <span style="flex:1">${tr("Statistik")}</span>
            <ha-icon class="caret" icon="mdi:chevron-down"></ha-icon>
          </summary>
          <div class="body rows">
            ${this._row(tr("Drucke gesamt"), `<span data-su1="tjobs">${num(d.totalsJobs, 0)}</span>`)}
            ${this._row(tr("Druckzeit gesamt"), `<span data-su1="ttime">${esc(d.totalsTime)}</span>`)}
            ${this._row(tr("Längster Druck"), `<span data-su1="tlong">${esc(d.longest)}</span>`)}
            ${this._row(tr("Filament gesamt"), `<span data-su1="tfil">${num(d.totalsFilament, 1, "m")}</span>`)}
            ${d.usage ? this._usageRows() : ""}
            ${d.tc ? this._toolChangeRows() : ""}
          </div>
        </details>
      </section>`;
  }

  _usageRows() {
    const u = this._d.usage;
    const e = this._ents;
    return [
      u.hasEnergy ? this._row(u.inProgress ? tr("Strom aktueller Druck") : tr("Strom letzter Druck"), `<span data-su1="uenergy">${num(u.energy, 2, "kWh")}</span>`, e.energyPrint) : "",
      u.hasCost ? this._row(u.inProgress ? tr("Kosten aktueller Druck") : tr("Kosten letzter Druck"), `<span data-su1="ucost">${fmtMoney(u.cost)}</span>`, e.costPrint) : "",
    ].join("");
  }

  _sectionMaintenance() {
    const items = this._d.maint;
    if (!items || !items.length) return "";
    // 2.5.0b2: how-to per item = Snapmaker's maintenance guide (a link, opens in a new tab)
    const guide = maintGuideUrl(LANG);
    const rows = items.map((m) => {
      const pct = Math.min(100, m.progress || 0);
      const tone = m.due ? "error" : pct >= 80 ? "warn" : "";
      // the air filter counts the top cover's real filter runtime (source "filter")
      const hours = m.interval_h ? (m.used_h === null || m.used_h === undefined ? "—"
        : `${num(m.used_h, 0)} / ${m.interval_h} h${m.source === "filter" ? ` ${tr("Filter")}` : ""}`) : "";
      const months = m.interval_m ? tr(m.interval_m === 1 ? "monatlich" : "alle {n} Monate", { n: m.interval_m }) : "";
      const used = m.firmware ? `${fmtInt(m.used)} / ${fmtInt(m.interval)} ${tr("Wechsel")}` : [hours, months].filter(Boolean).join(" · ") || "—";
      // The more advanced measure decides (integration: by = hours | months), like the bar
      const leftH = m.interval_h && m.remaining_h !== null && m.remaining_h !== undefined ? m.remaining_h : null;
      const leftD = m.interval_m && m.remaining_d !== null && m.remaining_d !== undefined ? m.remaining_d : null;
      const byDays = m.by ? m.by === "months" : leftD !== null && leftH === null;
      const left = m.firmware ? "" : m.due ? tr("fällig")
        : byDays && leftD !== null ? tr("noch {d} Tage", { d: Math.max(0, Math.round(leftD)) })
          : leftH !== null ? tr("noch {h} h", { h: Math.round(leftH) })
            : leftD !== null ? tr("noch {d} Tage", { d: Math.max(0, Math.round(leftD)) }) : "";
      return `
        <div class="m-item" data-due="${m.due ? 1 : 0}">
          <div class="m-top">
            <span class="m-name">${esc(tr(MAINT_LABELS[m.key] || m.key))}</span>
            <span class="t-label">${esc(used)}${left ? ` · ${esc(left)}` : ""}</span>
            <a class="m-guide" href="${esc(guide)}" target="_blank" rel="noopener noreferrer" data-guide
              title="${tr("Anleitung von Snapmaker")}" aria-label="${tr("Anleitung von Snapmaker")}"><ha-icon icon="mdi:book-open-variant"></ha-icon></a>
            ${m.firmware ? "" : `<button class="icon ghost" data-maint="${esc(m.key)}" title="${tr("Erledigt")}"><ha-icon icon="mdi:check"></ha-icon></button>`}
          </div>
          <div class="track" data-tone="${tone}"><i style="width:${pct}%"></i></div>
        </div>`;
    }).join("");
    const due = items.filter((m) => m.due).length;
    return `
      <section class="panel">
        <div class="panel-head">
          <ha-icon icon="mdi:wrench-clock"></ha-icon>
          <span class="panel-title">${tr("Wartung")}</span>
          ${due ? `<span class="chip sm" data-tone="error" style="margin-left:auto">${tr("{n} fällig", { n: due })}</span>` : ""}
        </div>
        <div class="m-list">${rows}</div>
        <div class="t-label">${tr("Gezählt in Druckstunden und Monaten (Monatswerte nach Snapmakers U1-Wartungsanleitung). Intervalle in den Optionen der Integration.")}
          <a href="${esc(guide)}" target="_blank" rel="noopener noreferrer" data-guidelink>${tr("Wartungsanleitung öffnen")}</a></div>
        ${this._backupLine()}
      </section>`;
  }

  /** Config backup: last snapshot and a "back up now" button. */
  _backupLine() {
    const b = this._d.backup;
    if (!b || !b.enabled) return "";
    const when = b.saved_at ? fmtDate(b.saved_at) : tr("noch keine");
    const info = [when, b.files ? tr(b.files === 1 ? "{n} Datei" : "{n} Dateien", { n: b.files }) : "", b.status === "error" ? tr("Fehler") : ""]
      .filter(Boolean).join(" · ");
    return `
        <div class="m-item" data-backup>
          <div class="m-top">
            <span class="m-name">${tr("Drucker-Konfiguration gesichert")}</span>
            <span class="t-label" title="${esc(b.folder || "")}">${esc(info)}</span>
            <button class="icon ghost" data-act="backup_config" title="${tr("Jetzt sichern")}"><ha-icon icon="mdi:content-save-cog-outline"></ha-icon></button>
          </div>
        </div>`;
  }

  _togglePower() {
    const p = this._d && this._d.power;
    if (!p || !p.available || p.shuttingDown || p.poweringOn) return;
    if (p.on) {
      if (this._d.active) {
        alert(tr("Der Drucker druckt gerade. Druck erst beenden oder abbrechen."));
        return;
      }
      if (!confirm(tr("Drucker herunterfahren und ausschalten?"))) return;
      this._hass.callService(DOMAIN, "power_off", this._entryData(), undefined, false).catch((err) => {
        const msg = (err && err.message) || String(err);
        // Crashed printer: does not answer but still counts as printing.
        if (!this._d.online && /druckt gerade/.test(msg)
          && confirm(`${msg}\n\n${tr("Der Drucker antwortet nicht. Trotzdem ausschalten?")}`)) {
          this._hass.callService(DOMAIN, "power_off", { ...this._entryData(), force: true });
        } else {
          alert(msg);
        }
      });
    } else {
      this._hass.callService(DOMAIN, "power_on", this._entryData());
    }
  }

  _toolChangeRows() {
    const tc = this._d.tc;
    const e = this._ents;
    return [
      this._row(tr("Werkzeugwechsel gesamt"), `<span data-su1="tctotal">${fmtInt(tc.total)}</span>`, e.toolChanges),
      this._row(tc.inProgress ? tr("Wechsel aktueller Druck") : tr("Wechsel letzter Druck"),
        `<span data-su1="tcprint">${this._tcPrintText(tc)}</span>`, e.toolChangesPrint),
      tc.heads.length ? this._row(tr("Wechsel je Kopf"), `<span data-su1="tcheads">${this._tcHeadsText(tc)}</span>`, e.toolChanges) : "",
      tc.threshold && tc.since !== null
        ? this._row(tr("Seit Wartung (max.)"), `<span data-su1="tcmaint">${this._tcMaintText(tc)}</span>`, e.toolChanges) : "",
    ].join("");
  }

  _tcPrintText(tc) {
    if (tc.print === null) return "—";
    const res = { complete: tr("fertig"), cancelled: tr("abgebrochen"), error: tr("Fehler") }[tc.result];
    return `${fmtInt(tc.print)}${!tc.inProgress && res ? ` <span class="tgt">(${res})</span>` : ""}`;
  }

  _tcHeadsText(tc) {
    // The row already says "per head": show custom names, else just the number like on the printer
    const own = (this._cfg.toolheads || []).map((t) => t && t.name);
    return tc.heads.map((h) => `${esc(own[h.index] || String(h.index + 1))}: ${fmtInt(h.switches)}`).join(" · ");
  }

  _tcMaintText(tc) {
    const warn = tc.since >= tc.threshold * 0.9;
    const txt = `${fmtInt(tc.since)} / ${fmtInt(tc.threshold)}`;
    return warn ? `<span style="color:var(--u1-warn, #f9a825)">${txt}</span>` : txt;
  }
};
