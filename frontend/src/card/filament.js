/**
 * 2.7: load or unload several heads in one go, like the multi-select on the printer's display.
 *
 * Two buttons above the heads open a dialog with all four heads. What works now is preselected,
 * the rest is greyed with the reason (same rules as in the head dialog, _filamentBlocked).
 * The integration does the work (service "filament" with "heads") and reports the progress per
 * head in the attribute filament_job – so it goes on when the card is closed, and a second
 * card shows the same.
 */

import { DOMAIN } from "../const.js";
import { esc } from "../format.js";
import { tr } from "../i18n.js";

const STATE_ICON = {
  waiting: "mdi:timer-sand", running: "mdi:progress-clock", done: "mdi:check-circle-outline",
  error: "mdi:alert-circle-outline", stopped: "mdi:minus-circle-outline", skipped: "mdi:debug-step-over",
};

export const FilamentMixin = (Base) => class extends Base {
  /** Current or last job from the integration, or null. */
  _filJob() {
    const st = this._st(this._ents && this._ents.filaments);
    return (st && st.attributes && st.attributes.filament_job) || null;
  }

  /** The buttons in the header of the heads; none without head states (same as in the head dialog). */
  _filBatchBtns() {
    const d = this._d;
    if (!d || !(d.headStates || []).length) return "";
    const job = this._filJob();
    if (job && job.running) {
      return `<button type="button" class="chip sm" data-filbatch="${esc(job.action)}" data-tone="active">
          <ha-icon icon="mdi:progress-clock"></ha-icon><span>${job.action === "unload" ? tr("Entladen läuft …") : tr("Laden läuft …")}</span></button>`;
    }
    const off = d.printing || d.paused || !d.online;
    const why = d.online ? tr("Während eines Drucks nicht möglich.") : tr("Der Drucker ist ausgeschaltet.");
    const btn = (action, icon, label, title) => `<button type="button" class="chip sm" data-filbatch="${action}"
          ${off ? "disabled" : ""} title="${esc(off ? why : title)}"><ha-icon icon="${icon}"></ha-icon><span>${label}</span></button>`;
    return btn("load", "mdi:tray-arrow-down", tr("Laden"), tr("Filament in mehrere Köpfe laden"))
      + btn("unload", "mdi:tray-arrow-up", tr("Entladen"), tr("Filament aus mehreren Köpfen entladen"));
  }

  _wireFilament(root) {
    root.querySelectorAll("[data-filbatch]").forEach((b) => b.addEventListener("click", () => this._openFilBatch(b.dataset.filbatch)));
  }

  _openFilBatch(action) {
    const job = this._filJob();
    const running = !!(job && job.running);
    const heads = (this._d && this._d.heads) || [];
    this._fil = {
      action: running ? job.action : action,
      // job shown in the dialog: the running one, else none until "start" is pressed
      job: running ? job.started : null,
      sel: new Set(heads.map((_, i) => i).filter((i) => !this._filamentBlocked(i, action))),
      error: "", busy: false,
    };
    this._filDraw();
  }

  /** Called with every update of the card: only draws an open dialog, and only if something changed. */
  _filRefresh() {
    this._filAdopt();
    const dlg = this._fil && this.shadowRoot.querySelector("dialog.u1fil");
    if (!dlg || !dlg.open) return;
    if (this._filKey() !== dlg._key) this._filDraw();
  }

  _filKey() {
    const f = this._fil, d = this._d || {};
    return JSON.stringify([f.action, f.job, [...f.sel], f.error, f.busy, this._filJob(), !!(d.printing || d.paused), !!d.online,
      ((d.heads) || []).map((h, i) => [h.name, h.material, h.color, this._filamentBlocked(i, f.action)])]);
  }

  /** One head: colour, name, material and on the right its state or the reason why not. */
  _filRow(i, { right = "", note = "", input = "", state = "" }) {
    const h = (this._d && this._d.heads[i]) || { name: `E${i}`, color: "" };
    const spool = this._spoolman() ? this._slotSpool(i) : null;
    const what = [h.loaded ? h.material : tr("Leer"), spool ? `#${spool.id} ${spool.name || ""}` : ""].filter(Boolean).join(" · ");
    return `<${input ? "label" : "div"} class="fil-row" data-filrow="${i}" data-state="${esc(state)}">
        ${input}<span class="spool-dot" style="--fil:${esc(h.loaded ? h.color || "var(--u1-outline)" : "transparent")}"></span>
        <span class="fil-what"><b>${esc(h.name)}</b><span class="t-label">${esc(what)}</span>
          ${note ? `<span class="t-label fil-note">${esc(note)}</span>` : ""}</span>${right}
      </${input ? "label" : "div"}>`;
  }

  _filDraw() {
    const host = this.shadowRoot.getElementById("u1dlg");
    if (!host || !this._fil) return;
    let dlg = host.querySelector("dialog.u1fil");
    if (!dlg) {
      host.insertAdjacentHTML("beforeend", `<dialog class="u1dlg u1fil"></dialog>`);
      dlg = host.querySelector("dialog.u1fil");
      dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
    }
    const f = this._fil, d = this._d || {}, job = this._filJob();
    const unload = f.action === "unload";
    const show = job && f.job !== null && job.started === f.job ? job : null;
    dlg.setAttribute("aria-label", unload ? tr("Filament entladen") : tr("Filament laden"));
    const n = f.sel.size, all = (d.heads || []).map((_, i) => i).filter((i) => !this._filamentBlocked(i, f.action));
    const locked = !!(d.printing || d.paused || !d.online);
    const body = show ? this._filProgress(show) : `
        <div class="fil-list">${(d.heads || []).map((_, i) => {
          const why = this._filamentBlocked(i, f.action);
          return this._filRow(i, { note: why, state: why ? "blocked" : "",
            input: `<input type="checkbox" data-filhead="${i}" ${why || f.busy ? "disabled" : ""} ${!why && f.sel.has(i) ? "checked" : ""} />` });
        }).join("")}</div>
        <div class="t-label">${unload
          ? tr("Der Reihe nach: Der Kopf fährt zur Abwurfposition, heizt auf die Filamenttemperatur und zieht das Filament zurück. Je Kopf dauert das ein paar Minuten.")
          : tr("Der Reihe nach: Der Einzug zieht ein eingestecktes Filament ein, danach wird die Düse gespült. Je Kopf dauert das ein paar Minuten.")}</div>
        ${locked ? `<div class="dlg-note"><ha-icon icon="mdi:information-outline"></ha-icon>${d.online ? tr("Während eines Drucks nicht möglich.") : tr("Der Drucker ist ausgeschaltet.")}</div>` : ""}
        ${f.error ? `<div class="dlg-note" data-tone="error"><ha-icon icon="mdi:alert-circle-outline"></ha-icon>${esc(f.error)}</div>` : ""}
        <div class="dlg-actions">
          ${all.length > 1 ? `<button type="button" class="outline" data-filall ${f.busy ? "disabled" : ""}>${n >= all.length ? tr("Keine") : tr("Alle")}</button>` : ""}
          <button type="button" class="filled" data-filstart ${!n || locked || f.busy ? "disabled" : ""}>
            <ha-icon icon="${unload ? "mdi:tray-arrow-up" : "mdi:tray-arrow-down"}"></ha-icon>${f.busy ? tr("Läuft …")
              : `${unload ? tr("Entladen") : tr("Laden")}${n ? ` (${n})` : ""}`}</button>
        </div>`;
    dlg.innerHTML = `<div class="dlg">
        <header class="dlg-head">
          <div class="dlg-title">${unload ? tr("Filament entladen") : tr("Filament laden")}</div>
          <button type="button" class="icon outline" data-close style="margin-left:auto" aria-label="${tr("Schließen")}"><ha-icon icon="mdi:close"></ha-icon></button>
        </header>${body}</div>`;
    dlg.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", () => dlg.close()));
    dlg.querySelectorAll("[data-filhead]").forEach((c) => c.addEventListener("change", () => {
      const i = Number(c.dataset.filhead);
      if (c.checked) f.sel.add(i); else f.sel.delete(i);
      this._filDraw();
    }));
    const on = (sel, fn) => { const b = dlg.querySelector(sel); if (b) b.addEventListener("click", fn); };
    on("[data-filall]", () => { f.sel = new Set(n >= all.length ? [] : all); this._filDraw(); });
    on("[data-filstart]", () => this._filStart());
    on("[data-filstop]", () => this._filStop());
    dlg._key = this._filKey();
    this._showDialog(dlg);
  }

  /** Progress per head while the job runs and its result afterwards. */
  _filProgress(job) {
    const text = {
      waiting: tr("wartet"), running: tr("Läuft …"),
      done: tr("fertig"), error: tr("Fehler"), stopped: tr("nicht ausgeführt"), skipped: tr("übersprungen"),
    };
    return `<div class="fil-list">${job.heads.map((h) => this._filRow(h.head, { state: h.state,
          right: `<span class="fil-state"><ha-icon icon="${STATE_ICON[h.state] || STATE_ICON.waiting}"></ha-icon>${esc(text[h.state] || h.state)}</span>` })).join("")}</div>
        ${job.error ? `<div class="dlg-note" data-tone="error"><ha-icon icon="mdi:alert-circle-outline"></ha-icon>${esc(job.error)}</div>` : ""}
        ${job.running ? `<div class="t-label">${job.stopping ? tr("Hört nach diesem Kopf auf.") : tr("Läuft weiter, auch wenn du das Fenster schließt.")}</div>` : ""}
        <div class="dlg-actions">
          ${job.running ? `<button type="button" class="outline" data-filstop ${job.stopping ? "disabled" : ""}><ha-icon icon="mdi:stop-circle-outline"></ha-icon>${tr("Nach diesem Kopf aufhören")}</button>` : ""}
          <button type="button" class="${job.running ? "outline" : "filled"}" data-close>${tr("Schließen")}</button>
        </div>`;
  }

  async _filStart() {
    const f = this._fil;
    const before = (this._filJob() || {}).started;
    const heads = [...f.sel].filter((i) => !this._filamentBlocked(i, f.action)).sort().map((i) => i + 1);
    if (!heads.length) return;
    f.busy = true;
    f.error = "";
    // the new job shows up in the attributes while the call is still running
    f.waitFor = before === undefined ? null : before;
    this._filDraw();
    try {
      await this._hass.callService(DOMAIN, "filament", { heads, action: f.action, ...this._entryData() }, undefined, false);
      const open = this.shadowRoot.querySelector("dialog.u1fil");
      if (!open || !open.open) this._toast(f.action === "unload" ? tr("Entladen fertig") : tr("Laden fertig"));
    } catch (err) {
      f.error = (err && (err.message || err.error)) || String(err);
      const open = this.shadowRoot.querySelector("dialog.u1fil");
      if (!open || !open.open) this._toast(f.error);
    }
    f.busy = false;
    this._filRefresh();
  }

  async _filStop() {
    try {
      await this._hass.callService(DOMAIN, "filament", { action: "stop", ...this._entryData() }, undefined, false);
    } catch (err) {
      this._toast((err && (err.message || err.error)) || String(err));
    }
  }

  /** The job that belongs to our own "start" has appeared: show its progress. */
  _filAdopt() {
    const f = this._fil, job = this._filJob();
    if (f && f.job === null && f.waitFor !== undefined && job && job.started !== f.waitFor) {
      f.job = job.started;
      delete f.waitFor;
    }
  }
};
