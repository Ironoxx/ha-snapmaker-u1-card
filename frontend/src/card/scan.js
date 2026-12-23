/**
 * 2.7 (#43): scan a spool label with the scanner of the Home Assistant app and put the
 * spool in a head. Idea and flow by bggsolar.
 *
 * The app tells the frontend that it has a scanner (hass.auth.external.config.
 * hasBarCodeScanner). Scanning runs over the frontend's message bus to the app:
 * bar_code/scan opens it, bar_code/scan_result and bar_code/aborted come back,
 * bar_code/close closes it, bar_code/notify shows a text and keeps it open.
 *
 * Cards have no official access to these messages. While a scan is open, the card
 * therefore listens in on bus.receiveMessage and always passes every message on, so the
 * frontend answers the app as usual. If a frontend update changes the bus, there is no
 * scan button (or no result) and the spool list stays the way to choose a spool.
 *
 * Labels: ".../spool/show/<id>" (Spoolman's address, also on the card's own labels) and
 * "web+spoolman:s-<id>".
 */

import { DOMAIN } from "../const.js";
import { esc } from "../format.js";
import { tr } from "../i18n.js";

/** Spool ID from the text of a label, or null if it is no Spoolman spool. */
export const spoolFromLabel = (text) => {
  const s = String(text || "").trim();
  const m = s.match(/^web\+spoolman:s-(\d{1,9})$/i) || s.match(/^https?:\/\/\S+\/spool\/show\/(\d{1,9})\/?(?:[?#]\S*)?$/i);
  return m && Number(m[1]) > 0 ? Number(m[1]) : null;
};

export const ScanMixin = (Base) => class extends Base {
  /** The app's message bus if it can scan, else null (browser, older app, changed frontend). */
  _scanBus() {
    const bus = this._hass && this._hass.auth && this._hass.auth.external;
    return bus && bus.config && bus.config.hasBarCodeScanner
      && typeof bus.fireMessage === "function" && typeof bus.receiveMessage === "function" ? bus : null;
  }

  /** Scan button: idx = head, null = choose the head afterwards. */
  _scanBtn(idx) {
    const sm = this._spoolman();
    if (!sm || !sm.online || !this._scanBus()) return "";
    const label = tr("Spule scannen");
    return idx === null
      ? `<button type="button" class="chip sm" data-spoolscan="" title="${tr("QR-Etikett einer Spule scannen")}">
            <ha-icon icon="mdi:qrcode-scan"></ha-icon><span>${label}</span></button>`
      : `<button type="button" class="spool-scan" data-spoolscan="${idx}" title="${tr("QR-Etikett einer Spule scannen")}">
            <ha-icon icon="mdi:qrcode-scan"></ha-icon><span>${label}</span></button>`;
  }

  _wireScan(root) {
    root.querySelectorAll("[data-spoolscan]").forEach((b) => b.addEventListener("click", (e) => {
      e.stopPropagation();
      this._scanSpool(b.dataset.spoolscan === "" ? null : Number(b.dataset.spoolscan));
    }));
  }

  /** Open the app's scanner; the result continues in _scanned(). */
  _scanSpool(idx) {
    const bus = this._scanBus();
    if (!bus) return;
    if (this._scanStop) this._scanStop(); // an older scan that never ended
    const head = idx === null ? null : ((this._d && this._d.heads[idx]) || {}).name || `E${idx}`;
    const own = Object.prototype.hasOwnProperty.call(bus, "receiveMessage");
    const before = bus.receiveMessage;
    let open = true;
    const listen = (msg) => {
      if (!open || !msg || msg.type !== "command") return;
      if (msg.command === "bar_code/aborted") {
        stop();
        if (msg.payload && msg.payload.reason === "alternative_options" && idx !== null) this._openSpoolPicker(idx);
      } else if (msg.command === "bar_code/scan_result") {
        const id = spoolFromLabel(msg.payload && msg.payload.rawValue);
        if (id === null) {
          bus.fireMessage({ type: "bar_code/notify", payload: { message: tr("Das ist kein Spulen-Etikett von Spoolman.") } });
          return;
        }
        stop();
        bus.fireMessage({ type: "bar_code/close" });
        this._scanned(id, idx);
      }
    };
    const relay = function (msg) {
      try { listen(msg); } catch (err) { console.warn("snapmaker-u1-card: scan", err); }
      return before.call(this, msg);
    };
    const stop = () => {
      open = false;
      this._scanStop = null;
      // Only undo our own change: if somebody hooked in after us, relay just passes on
      if (bus.receiveMessage !== relay) return;
      if (own) bus.receiveMessage = before; else delete bus.receiveMessage;
    };
    bus.receiveMessage = relay;
    this._scanStop = stop;
    bus.fireMessage({ type: "bar_code/scan", payload: {
      title: head ? tr("Spule für {head}", { head }) : tr("Spule scannen"),
      description: tr("QR-Code auf dem Etikett der Spule scannen."),
      ...(head ? { alternative_option_label: tr("Aus der Liste wählen") } : {}),
    } });
  }

  /** A spool label was read: assign at once if nothing speaks against it, else ask. */
  _scanned(id, idx) {
    const sm = this._spoolman();
    const spool = sm && (sm.spools || []).find((s) => s.id === id);
    if (!spool) {
      this._scanDialog(id, null, idx, []);
      return;
    }
    const notes = idx === null ? [] : this._scanNotes(spool, idx);
    if (idx !== null && !notes.length) this._scanAssign(spool, idx, null);
    else this._scanDialog(id, spool, idx, notes);
  }

  /** What to know before the spool goes into this head: [{text, block}]; block = not possible. */
  _scanNotes(spool, idx) {
    const d = this._d, sm = this._spoolman() || {};
    const slot = (this._slots() || [])[idx] || {};
    const name = (i) => ((d && d.heads[i]) || {}).name || `E${i}`;
    const cur = this._slotSpool(idx);
    const notes = [];
    if (cur && cur.id === spool.id) return [{ text: tr("Diese Spule ist {head} schon zugeordnet.", { head: name(idx) }), block: true }];
    const running = !!(d && (d.printing || d.paused));
    // SpoolLink: the printer keeps the spool, the integration refuses a change during a print
    if (running && sm.spoollink) return [{ text: tr("Während eines Drucks nicht möglich."), block: true }];
    if (cur) notes.push({ text: tr("{head} hat schon Spule #{id} {name}. Sie wird ersetzt.", { head: name(idx), id: cur.id, name: cur.name || "" }) });
    const other = Object.entries(sm.slots || {}).find(([k, v]) => v && v.id === spool.id && Number(k) !== idx);
    if (other) notes.push({ text: tr("Die Spule ist noch {head} zugeordnet und wird dort gelöst.", { head: name(Number(other[0])) }) });
    if (!slot.loaded) {
      notes.push({ text: tr("{head} meldet kein Filament. Am besten erst laden, dann scannen.", { head: name(idx) }) });
    } else if (slot.official && !sm.spoollink) {
      if ((slot.type || "").toUpperCase() !== String(spool.material || "").toUpperCase().split(/[\s-]/)[0]) {
        notes.push({ text: tr("Der RFID-Tag in {head} meldet {type}. Material und Farbe des Tags bleiben am Drucker.", { head: name(idx), type: slot.type || "?" }) });
      }
    }
    if (running) {
      notes.push({ text: slot.official ? tr("Es läuft gerade ein Druck.")
        : tr("Es läuft ein Druck: Material und Farbe bekommt der Drucker erst danach.") });
    }
    return notes;
  }

  async _scanAssign(spool, idx, dlg) {
    const d = this._d;
    const head = ((d && d.heads[idx]) || {}).name || `E${idx}`;
    try {
      await this._hass.callService(DOMAIN, "set_spool", { slot: idx + 1, spool_id: spool.id, ...this._entryData() }, undefined, false);
      if (dlg) dlg.close();
      this._toast(tr("Spule #{id} in {head}", { id: spool.id, head }));
    } catch (err) {
      const text = (err && (err.message || err.error)) || String(err);
      if (dlg) this._scanError(dlg, text); else this._scanDialog(spool.id, spool, idx, [{ text, block: true }]);
    }
  }

  _scanError(dlg, text) {
    const box = dlg.querySelector(".dlg-error");
    box.hidden = false;
    box.textContent = text;
    dlg.querySelectorAll("button").forEach((b) => { b.disabled = false; });
  }

  /** Dialog after a scan: the spool, the head (or the choice of one) and what to know. */
  _scanDialog(id, spool, idx, notes) {
    const host = this.shadowRoot.getElementById("u1dlg");
    if (!host) return;
    let dlg = host.querySelector("dialog.u1scan");
    if (!dlg) {
      host.insertAdjacentHTML("beforeend", `<dialog class="u1dlg u1scan" aria-label="${tr("Spule scannen")}"></dialog>`);
      dlg = host.querySelector("dialog.u1scan");
      dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
    }
    const heads = (this._d && this._d.heads) || [];
    const blocked = !spool || notes.some((n) => n.block);
    const rest = spool && spool.remaining_weight != null ? `${Math.round(spool.remaining_weight)} g` : "";
    const pick = spool && idx === null ? `
        <div class="t-label">${tr("In welchen Kopf kommt Spule #{id}?", { id })}</div>
        <div class="chips">${heads.map((h, i) => {
          const cur = this._slotSpool(i);
          const what = [h.loaded ? h.material : tr("Leer"), cur ? `#${cur.id}` : ""].filter(Boolean).join(" · ");
          return `<button type="button" class="chip" data-scanhead="${i}" title="${esc(what)}">
            <span class="spool-dot" style="--fil:${esc(h.color)}"></span><span>${esc(h.name)}</span><span class="t-label">${esc(what)}</span></button>`;
        }).join("")}</div>` : "";
    dlg.innerHTML = `<div class="dlg">
        <header class="dlg-head">
          ${spool ? `<span class="spool-dot big" style="--fil:${esc(spool.color || "var(--u1-outline)")}"></span>` : ""}
          <div style="min-width:0">
            <div class="dlg-title">#${id} ${esc(spool ? spool.name || "" : "")}</div>
            <div class="t-label">${esc(spool ? [spool.vendor, spool.material, rest].filter(Boolean).join(" · ") : "")}</div></div>
          <button type="button" class="icon outline" data-close style="margin-left:auto" aria-label="${tr("Schließen")}"><ha-icon icon="mdi:close"></ha-icon></button>
        </header>
        ${spool ? "" : `<div class="dlg-note" data-tone="error"><ha-icon icon="mdi:database-off"></ha-icon>${tr("Spule #{id} gibt es in Spoolman nicht, oder sie ist archiviert.", { id })}</div>`}
        ${notes.map((n) => `<div class="dlg-note"><ha-icon icon="mdi:information-outline"></ha-icon>${esc(n.text)}</div>`).join("")}
        ${pick}
        <div class="dlg-error" hidden></div>
        <div class="dlg-actions">
          <button type="button" class="outline" data-close>${blocked ? tr("Schließen") : tr("Abbrechen")}</button>
          ${!blocked && idx !== null ? `<button type="button" class="filled" data-scanok><ha-icon icon="mdi:check"></ha-icon>${esc(tr("In {head}", { head: (heads[idx] || {}).name || `E${idx}` }))}</button>` : ""}
        </div>
      </div>`;
    dlg.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", () => dlg.close()));
    dlg.querySelectorAll("[data-scanhead]").forEach((b) => b.addEventListener("click", () => {
      const i = Number(b.dataset.scanhead);
      const found = this._scanNotes(spool, i);
      if (found.length) { this._scanDialog(id, spool, i, found); return; }
      dlg.querySelectorAll("button").forEach((x) => { x.disabled = true; });
      this._scanAssign(spool, i, dlg);
    }));
    const ok = dlg.querySelector("[data-scanok]");
    if (ok) ok.addEventListener("click", () => {
      dlg.querySelectorAll("button").forEach((x) => { x.disabled = true; });
      this._scanAssign(spool, idx, dlg);
    });
    this._showDialog(dlg);
  }
};
