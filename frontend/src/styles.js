/** Card styles: everything through theme tokens, each with a fallback. */

export const STYLES = `
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :host {
    display: block;
    container-type: inline-size;
    container-name: u1;

    --u1-gap: 12px;
    --u1-pad: 16px;

    --u1-surface: var(--ha-card-background, var(--card-background-color, #1a1b21));
    --u1-panel: var(--md-sys-color-surface-container, var(--secondary-background-color, #1e1f25));
    --u1-panel-high: var(--md-sys-color-surface-container-high, var(--u1-panel));
    --u1-panel-highest: var(--md-sys-color-surface-container-highest, var(--u1-panel-high));
    --u1-on: var(--md-sys-color-on-surface, var(--primary-text-color, #e3e1e9));
    --u1-on-variant: var(--md-sys-color-on-surface-variant, var(--secondary-text-color, #c6c6d0));
    --u1-outline: var(--md-sys-color-outline-variant, var(--divider-color, #45464f));
    --u1-primary: var(--md-sys-color-primary, var(--primary-color, #b5c4ff));
    --u1-on-primary: var(--md-sys-color-on-primary, #1c2d61);
    --u1-primary-container: var(--md-sys-color-primary-container, #344479);
    --u1-on-primary-container: var(--md-sys-color-on-primary-container, #dce1ff);
    --u1-error: var(--md-sys-color-error, var(--error-color, #ffb4ab));
    --u1-error-container: var(--md-sys-color-error-container, #93000a);
    --u1-on-error-container: var(--md-sys-color-on-error-container, #ffdad6);
    --u1-warn: var(--warning-color, #ffa600);
    --u1-ok: var(--success-color, #43a047);

    --u1-r-xl: var(--md-sys-shape-corner-extra-large, 28px);
    --u1-r-l: var(--md-sys-shape-corner-large, 16px);
    --u1-r-m: var(--md-sys-shape-corner-medium, 12px);
    --u1-r-s: var(--md-sys-shape-corner-small, 8px);
    --u1-r-full: var(--md-sys-shape-corner-full, 9999px);

    --u1-elev1: var(--md-sys-elevation-level1, 0 1px 3px rgba(0,0,0,.2));
    --u1-elev2: var(--md-sys-elevation-level2, 0 3px 6px rgba(0,0,0,.24));

    --u1-motion: var(--md-sys-motion-standard-effects-default, 200ms cubic-bezier(0.34,0.80,0.34,1));
    --u1-motion-slow: var(--md-sys-motion-standard-spatial-default, 500ms cubic-bezier(0.27,1.06,0.18,1));

    --u1-font: var(--font-family, var(--primary-font-family, system-ui, sans-serif));
    --u1-mono: ui-monospace, "SF Mono", "JetBrains Mono", "Roboto Mono", monospace;
    /* 2.2: numbers in the card font with even digit widths; monospace only for G-code */
    --u1-num: var(--u1-font);
    /* type scale: 11 label · 13 small · 14 body · 16 value · 28 hero */
    --u1-fs-label: 11px; --u1-fs-small: 13px; --u1-fs-body: 14px; --u1-fs-value: 16px; --u1-fs-hero: 28px;

    font-family: var(--u1-font);
    color: var(--u1-on);
  }

  ha-card {
    padding: var(--u1-pad);
    display: flex;
    flex-direction: column;
    gap: var(--u1-gap);
    overflow: hidden;
  }

  :host([bare-one]) ha-card { padding: 0; }
  :host([bare-one]) .layout.bare { grid-template-columns: minmax(0, 1fr); }
  :host([bare-one]) .layout.bare > .panel { grid-column: auto; }
  :host([bare-one]) .layout.bare > .panel { background: transparent; }
  :host([bare-one]) .layout.bare > .panel.stage { border-radius: inherit; }

  /* ── Typography (Material type scale) ────────────────────────────────── */
  .t-title {
    font-size: var(--md-sys-typescale-title-large-size, 22px);
    font-weight: var(--md-sys-typescale-title-large-weight, 400);
    line-height: var(--md-sys-typescale-title-large-line-height, 28px);
  }
  .t-label {
    font-size: var(--md-sys-typescale-label-medium-size, 12px);
    font-weight: var(--md-sys-typescale-label-medium-weight, 500);
    letter-spacing: var(--md-sys-typescale-label-medium-tracking, .5px);
    line-height: var(--md-sys-typescale-label-medium-line-height, 16px);
    color: var(--u1-on-variant);
  }
  .t-body {
    font-size: var(--md-sys-typescale-body-medium-size, 14px);
    line-height: var(--md-sys-typescale-body-medium-line-height, 20px);
  }
  .mono { font-variant-numeric: tabular-nums; }
  .con-log { font-family: var(--u1-mono); }

  /* ── Header ──────────────────────────────────────────────────────────── */
  .head { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
  .head-icon {
    width: 48px; height: 48px; flex-shrink: 0;
    border-radius: var(--u1-r-l);
    background: var(--u1-primary-container);
    color: var(--u1-on-primary-container);
    display: flex; align-items: center; justify-content: center;
    transition: background var(--u1-motion);
  }
  .head-icon[data-tone="error"] { background: var(--u1-error-container); color: var(--u1-on-error-container); }
  .head-text { flex: 1; min-width: 120px; }
  .head-brand {
    font-size: var(--md-sys-typescale-label-small-size, 11px);
    letter-spacing: .18em; text-transform: uppercase;
    color: var(--u1-on-variant);
  }
  .chips { display: flex; gap: 8px; flex-wrap: wrap; }
  .chip {
    display: inline-flex; align-items: center; gap: 6px;
    height: 32px; padding: 0 12px;
    border-radius: var(--u1-r-s);
    border: 1px solid var(--u1-outline);
    background: transparent;
    color: var(--u1-on-variant);
    font-size: var(--md-sys-typescale-label-large-size, 14px);
    font-weight: var(--md-sys-typescale-label-large-weight, 500);
    white-space: nowrap;
    transition: background var(--u1-motion), color var(--u1-motion), border-color var(--u1-motion);
  }
  /* 2.4.0b4: one look for every chosen option chip (filters, folders, metrics, notification events) */
  button.chip[aria-pressed="true"], .chip.sel {
    background: var(--u1-primary-container); color: var(--u1-on-primary-container); border-color: transparent; }
  button.chip { cursor: pointer; }
  .chip[data-tone="active"]   { background: var(--u1-primary-container); color: var(--u1-on-primary-container); border-color: transparent; }
  .chip[data-tone="warn"]     { background: color-mix(in srgb, var(--u1-warn) 22%, transparent); color: var(--u1-warn); border-color: transparent; }
  .chip[data-tone="error"]    { background: var(--u1-error-container); color: var(--u1-on-error-container); border-color: transparent; }
  .chip[data-tone="ok"]       { background: color-mix(in srgb, var(--u1-ok) 20%, transparent); color: var(--u1-ok); border-color: transparent; }
  .chip .dot { width: 8px; height: 8px; border-radius: 50%; background: currentColor; flex-shrink: 0; }
  .chip.live .dot { animation: pulse 2s ease-in-out infinite; }
  @keyframes pulse { 0%,100% { opacity: 1 } 50% { opacity: .3 } }

  /* ── Grid ────────────────────────────────────────────────────────────── */
  /* 2.6 (#35): minmax(0, 1fr), not 1fr (= minmax(auto, 1fr)): a nowrap row or a long
     file name must not widen the column past the card in a narrow host (pop-up, swipe card) */
  .layout { display: grid; gap: var(--u1-gap); grid-template-columns: minmax(0, 1fr); }
  @container u1 (min-width: 660px) {
    .layout { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .span2 { grid-column: span 2; }
  }
  @container u1 (min-width: 1040px) {
    .layout { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .span3 { grid-column: span 3; }
    :host { --u1-pad: 20px; --u1-gap: 16px; }
  }

  /* layout: tablet – camera/job column beside the tabs. Both columns are
     containers named u1 themselves, so the grid rules above follow the
     column width instead of the card width. */
  .tablet { display: grid; gap: var(--u1-gap); grid-template-columns: minmax(0, 1fr); align-items: start; }
  .tablet-side, .tablet-main {
    container-type: inline-size; container-name: u1;
    display: flex; flex-direction: column; gap: var(--u1-gap); min-width: 0;
  }
  .tablet-side > .panel { width: 100%; }
  .tablet-main > .tabs { margin: 0; padding: 0; }
  /* The right column is narrower than the card: the layer view takes its full width */
  .tablet-main .layout > .lv-panel { grid-column: 1 / -1; }
  @container u1 (min-width: 900px) {
    .tablet { grid-template-columns: minmax(0, 11fr) minmax(0, 9fr); }
  }
  @container u1 (min-width: 1500px) {
    .tablet { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  }

  /* Emergency stop: hold mode fills the button while pressed */
  button.danger { position: relative; overflow: hidden; }
  button.danger > span { position: relative; }
  button.danger .hold-fill {
    position: absolute; inset: 0; transform-origin: left; transform: scaleX(0);
    background: color-mix(in srgb, var(--u1-error) 55%, transparent);
  }
  button.danger.holding .hold-fill { transform: scaleX(1); transition: transform 1s linear; }
  button.danger.hold { touch-action: none; user-select: none; -webkit-user-select: none; }
  button.danger.strong { background: var(--u1-error); color: var(--md-sys-color-on-error, #690005); }

  /* Confirm dialog */
  dialog.u1confirm {
    border: none; padding: 0; margin: auto; width: min(420px, calc(100vw - 32px));
    border-radius: var(--u1-r-xl); background: var(--u1-panel-high); color: var(--u1-on);
    box-shadow: var(--md-sys-elevation-level3, 0 8px 24px rgba(0,0,0,.4));
  }
  dialog.u1confirm::backdrop { background: rgba(0,0,0,.5); }
  dialog.u1confirm .confirm-head { display: flex; gap: 12px; align-items: center; }
  dialog.u1confirm .confirm-head ha-icon { --mdc-icon-size: 28px; color: var(--u1-primary); flex-shrink: 0; }
  dialog.u1confirm[data-tone="error"] .confirm-head ha-icon { color: var(--u1-error); }
  dialog.u1confirm .t-body { color: var(--u1-on-variant); }
  dialog.u1confirm .dlg-actions { flex-wrap: wrap; }
  dialog.u1confirm .dlg-actions button { min-width: 0; flex: 1 1 140px; }

  .panel {
    min-width: 0; /* 2.6 (#35): grid items shrink with the card */
    background: var(--u1-panel);
    border-radius: var(--u1-r-l);
    padding: 14px;
    display: flex; flex-direction: column; gap: 12px;
    min-width: 0;
  }
  .panel-head { display: flex; align-items: center; gap: 8px; }
  .panel-head ha-icon { --mdc-icon-size: 18px; color: var(--u1-on-variant); }
  .panel-title {
    font-size: var(--md-sys-typescale-title-small-size, 14px);
    font-weight: var(--md-sys-typescale-title-small-weight, 500);
    letter-spacing: var(--md-sys-typescale-title-small-tracking, .1px);
  }

  /* ── Image area ──────────────────────────────────────────────────────── */
  .stage { padding: 0; overflow: hidden; gap: 0; }
  /* Printer display (paxx12 mirror): own view; touch on = accent border, no page scrolling on it */
  /* 2.2: the display panel is only as wide as the display itself */
  section.panel.display { width: fit-content; max-width: 100%; justify-self: start; }
  section.panel.display [data-display-hint] { max-width: 100%; }
  .display-frame {
    position: relative; width: 100%; margin-inline: auto; overflow: hidden;
    border-radius: var(--u1-r-m); background: #000; touch-action: pan-y;
  }
  .display-frame img {
    position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain;
    user-select: none; -webkit-user-drag: none;
  }
  .display-frame .zoom-ctl { z-index: 3; }
  .display-frame:hover .zoom-ctl { opacity: 1; }
  .display-frame:fullscreen { max-height: none !important; max-width: none !important; background: #000; }
  button.zoom-btn[data-display-touch][aria-pressed="true"] { background: var(--u1-primary); color: var(--u1-on-primary, #fff); }
  .display-frame.touch { touch-action: none; cursor: pointer; user-select: none; }
  .display-frame.touch::after {
    content: ""; position: absolute; inset: 0; pointer-events: none;
    border: 2px solid var(--u1-primary); border-radius: inherit;
  }
  .frame {
    position: relative; width: 100%;
    background: var(--md-sys-color-surface-container-lowest, #0d0e13);
    overflow: hidden;
  }
  /* 2.7: fixed camera height (camera_height) on a phone: at most as high as the picture, no black bars */
  @media (max-width: 600px) {
    .frame.cam-fixed:not(:fullscreen) { height: auto !important; min-height: 0 !important;
      aspect-ratio: var(--cam-ratio, 16 / 9); max-height: var(--cam-max); }
  }
  .frame img {
    position: absolute; inset: 0; width: 100%; height: 100%;
    display: block; background: inherit;
  }
  .frame .veil {
    position: absolute; inset: 0; pointer-events: none;
    transition: backdrop-filter var(--u1-motion), background var(--u1-motion);
  }
  .frame[data-dim="1"] .veil { background: rgba(0,0,0,.45); }
  .badge-stale {
    position: absolute; top: 10px; right: 10px; z-index: 3; display: none;
    align-items: center; gap: 6px; height: 28px; padding: 0 10px;
    border-radius: var(--u1-r-s);
    background: color-mix(in srgb, var(--u1-warn) 90%, black);
    color: #000;
    font-size: var(--md-sys-typescale-label-small-size, 11px); font-weight: 700;
  }
  .frame[data-stale="1"] .badge-stale { display: inline-flex; }
  /* Zoom: the page scrolls vertically, two fingers go to the card */
  .stage .frame { touch-action: pan-y; }
  .stage .frame.zoomed { touch-action: none; cursor: grab; user-select: none; }
  .stage .frame.zoomed:active { cursor: grabbing; }
  .stage .frame img { -webkit-user-drag: none; user-select: none; }
  .frame img { will-change: transform; }
  /* WebRTC video over the MJPEG image; visible once it plays */
  .frame video[data-rtc] {
    position: absolute; inset: 0; width: 100%; height: 100%; display: block;
    background: transparent; opacity: 0; transition: opacity var(--u1-motion); will-change: transform;
  }
  .frame.rtc-on video[data-rtc] { opacity: 1; }
  /* RTSP through Home Assistant (ha-camera-stream); gestures stay on the frame */
  .frame [data-hastream] {
    position: absolute; inset: 0; width: 100%; height: 100%; display: block; pointer-events: none;
    opacity: 0; transition: opacity var(--u1-motion); will-change: transform; --video-max-height: 100%;
  }
  .frame.rtc-on [data-hastream] { opacity: 1; }
  .zoom-ctl { position: absolute; right: 10px; top: 50%; transform: translateY(-50%); z-index: 3;
    display: flex; flex-direction: column; gap: 6px; opacity: .55; transition: opacity var(--u1-motion); }
  .frame:hover .zoom-ctl, .frame.zoomed .zoom-ctl { opacity: 1; }
  button.zoom-btn { width: 44px; height: 44px; padding: 0; border-radius: 50%; background: rgba(0,0,0,.55); color: #fff; box-shadow: none; }
  button.zoom-btn ha-icon { --mdc-icon-size: 22px; }
  button.zoom-btn[hidden] { display: none; }
  .zoom-badge { position: absolute; left: 50%; top: 10px; transform: translateX(-50%); z-index: 3; padding: 2px 8px; border-radius: var(--u1-r-s);
    background: rgba(0,0,0,.55); color: #fff; font-size: 12px; font-family: var(--u1-num); }
  .zoom-badge[hidden] { display: none; }
  .frame:fullscreen { height: 100% !important; min-height: 0 !important; background: #000; }
  .frame:fullscreen img, .frame:fullscreen video[data-rtc] { object-fit: contain !important; }
  /* Fullscreen on a big screen: overlays grow with it instead of staying phone-sized */
  @media (min-width: 1200px) {
    .frame:fullscreen :is(.hud, .thumb, .cam-top, .zoom-ctl, .zoom-badge, .badge-stale) { zoom: 1.5; }
  }
  @media (min-width: 1900px) {
    .frame:fullscreen :is(.hud, .thumb, .cam-top, .zoom-ctl, .zoom-badge, .badge-stale) { zoom: 2; }
  }
  .thumb {
    position: absolute; left: 10px; bottom: 10px; z-index: 3;
    background: color-mix(in srgb, var(--u1-panel) 85%, transparent);
    border: 1px solid var(--u1-outline);
    border-radius: var(--u1-r-m);
    padding: 6px; display: flex; flex-direction: column; gap: 4px;
    align-items: center; max-width: 130px;
    backdrop-filter: blur(8px);
  }
  .thumb img { position: static; width: 72px; height: 72px; object-fit: contain; background: transparent; }
  .thumb span {
    font-size: 10px; color: var(--u1-on-variant); max-width: 118px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .overlay {
    position: absolute; inset: 0; z-index: 2;
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px;
    text-align: center; padding: 16px;
  }
  .overlay-ring {
    width: 64px; height: 64px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    background: var(--u1-primary-container); color: var(--u1-on-primary-container);
    box-shadow: var(--u1-elev2);
  }
  .overlay-ring[data-tone="warn"]  { background: color-mix(in srgb, var(--u1-warn) 30%, var(--u1-panel)); color: var(--u1-warn); }
  .overlay-ring[data-tone="error"] { background: var(--u1-error-container); color: var(--u1-on-error-container); }
  .overlay-ring ha-icon { --mdc-icon-size: 32px; }
  .overlay-title {
    font-size: var(--md-sys-typescale-title-medium-size, 16px);
    font-weight: var(--md-sys-typescale-title-medium-weight, 500);
  }
  .overlay-sub { font-size: 12px; color: var(--u1-on-variant); max-width: 30ch; }
  /* 2.7: why the firmware paused (e.g. foreign object on the bed) */
  .overlay-reason { font-size: 14px; font-weight: 500; color: var(--u1-warn); max-width: 34ch; }

  .stage-actions {
    display: flex; gap: 8px; padding: 12px; flex-wrap: wrap;
    border-top: 1px solid var(--u1-outline);
  }

  /* ── Controls ────────────────────────────────────────────────────────── */
  button {
    font-family: inherit; cursor: pointer; border: none;
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    height: 40px; padding: 0 20px;
    border-radius: var(--u1-r-full);
    background: var(--u1-panel-highest); color: var(--u1-on);
    font-size: var(--md-sys-typescale-label-large-size, 14px);
    font-weight: var(--md-sys-typescale-label-large-weight, 500);
    letter-spacing: var(--md-sys-typescale-label-large-tracking, .1px);
    transition: background var(--u1-motion), color var(--u1-motion), box-shadow var(--u1-motion);
  }
  button ha-icon { --mdc-icon-size: 18px; }
  button:hover { background: color-mix(in srgb, var(--u1-on) 10%, var(--u1-panel-highest)); }
  button:active { box-shadow: none; transform: scale(.98); }
  button:focus-visible { outline: 3px solid var(--u1-primary); outline-offset: 2px; }
  button[disabled] { opacity: .38; pointer-events: none; }
  button.filled { background: var(--u1-primary); color: var(--u1-on-primary); box-shadow: var(--u1-elev1); }
  button.filled:hover { background: color-mix(in srgb, var(--u1-on-primary) 8%, var(--u1-primary)); }
  button.tonal { background: var(--u1-primary-container); color: var(--u1-on-primary-container); }
  button.danger { background: var(--u1-error-container); color: var(--u1-on-error-container); }
  button.outline { background: transparent; border: 1px solid var(--u1-outline); color: var(--u1-on); }
  button.on { background: color-mix(in srgb, var(--u1-warn) 26%, transparent); color: var(--u1-warn); }
  button.grow { flex: 1 1 130px; }
  button.icon { width: 40px; padding: 0; }

  /* ── Value grid ──────────────────────────────────────────────────────── */
  .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(92px, 1fr)); gap: 10px; }
  .stat {
    background: var(--u1-panel-high); border-radius: var(--u1-r-m);
    padding: 10px; min-width: 0;
    display: flex; flex-direction: column; justify-content: space-between;
  }
  .stat .k {
    font-size: var(--md-sys-typescale-label-small-size, 11px);
    letter-spacing: .04em; text-transform: uppercase; color: var(--u1-on-variant);
    line-height: 1.25; hyphens: auto; overflow-wrap: anywhere;
  }
  .stat .v {
    font-family: var(--u1-num); font-variant-numeric: tabular-nums; font-weight: 500;
    font-size: var(--u1-fs-value); margin-top: 4px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .stat .v.sm { font-size: var(--u1-fs-value); }

  /* ── Progress ────────────────────────────────────────────────────────── */
  .job-file {
    font-size: var(--u1-fs-small); font-weight: 500; color: var(--u1-on-variant);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .job-pct-row { display: flex; align-items: baseline; gap: 8px; }
  /* 2.2: slicer preview next to file name and progress */
  .job-top { display: flex; gap: 14px; align-items: center; min-width: 0; }
  .job-top > .job-main { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; gap: 8px; }
  .job-thumb { flex: 0 0 auto; width: 88px; height: 88px; border-radius: var(--u1-r-m); background: var(--u1-panel-high);
    display: grid; place-items: center; overflow: hidden; }
  .job-thumb img { width: 100%; height: 100%; object-fit: contain; }
  .job-pct {
    font-variant-numeric: tabular-nums; font-weight: 500;
    font-size: var(--u1-fs-hero); line-height: 1;
  }
  .track {
    height: var(--ha-progress-bar-track-height, 8px);
    border-radius: var(--ha-progress-bar-border-radius, 8px);
    background: var(--ha-progress-bar-track-color, var(--u1-panel-highest));
    overflow: hidden;
  }
  .track > i {
    display: block; height: 100%; width: 0%;
    border-radius: inherit;
    background: var(--ha-progress-bar-indicator-color, var(--u1-primary));
    transition: width var(--u1-motion-slow);
  }
  .track[data-tone="warn"]  > i { background: var(--u1-warn); }
  .track[data-tone="error"] > i { background: var(--u1-error); }

  /* 2.2: filament per head of the last print */
  button.use-chart { all: unset; box-sizing: border-box; display: flex; flex-direction: column; gap: 6px; width: 100%;
    margin-top: 12px; padding: 10px 12px; border-radius: var(--u1-r-m); background: var(--u1-panel-high); cursor: pointer; }
  button.use-chart:focus-visible { outline: 2px solid var(--u1-primary); outline-offset: 2px; }
  .use-head { display: flex; align-items: center; justify-content: space-between; }
  .use-head ha-icon { --mdc-icon-size: 18px; color: var(--u1-on-variant); transition: transform var(--u1-motion); }
  button.use-chart[aria-expanded="true"] .use-head ha-icon { transform: rotate(180deg); }
  .use-row { display: grid; grid-template-columns: minmax(48px, auto) 1fr auto; align-items: center; gap: 10px;
    font-size: var(--u1-fs-small); }
  .use-name { color: var(--u1-on-variant); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .use-bar { height: 10px; border-radius: 5px; background: var(--u1-panel-highest); overflow: hidden; }
  .use-bar i { display: block; height: 100%; border-radius: inherit;
    box-shadow: inset 0 0 0 1.5px color-mix(in srgb, var(--u1-on) 40%, transparent); }
  .use-g { font-variant-numeric: tabular-nums; font-weight: 500; text-align: right; min-width: 44px; }
  .use-detail { font-size: var(--u1-fs-label); color: var(--u1-on-variant); padding: 0 0 4px 0; }

  .fw-variant { display: inline-block; padding: 0 6px; border-radius: 6px; font-size: var(--u1-fs-label); font-weight: 600;
    background: color-mix(in srgb, var(--u1-primary) 18%, transparent); color: var(--u1-primary); }

  /* ── Print heads ─────────────────────────────────────────────────────── */
  /* 2.2: the spool of the printing head turns slowly */
  svg.spool .spool-rot { transform-origin: 30px 30px; transform-box: view-box; }
  svg.spool.spin .spool-rot { animation: u1-spool 6s linear infinite; }
  @keyframes u1-spool { to { transform: rotate(-360deg); } }
  @media (prefers-reduced-motion: reduce) { svg.spool.spin .spool-rot { animation: none; } }
  .heads { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }
  .head-card {
    background: var(--u1-panel-high); border-radius: var(--u1-r-m);
    padding: 10px; display: flex; flex-direction: column; gap: 8px;
    border: 2px solid transparent;
    transition: border-color var(--u1-motion), background var(--u1-motion);
    min-width: 0;
  }
  .head-card[data-active="1"] { border-color: var(--u1-primary); background: var(--u1-panel-highest); }
  .head-card-top { display: flex; align-items: center; gap: 8px; }
  .spool { width: 42px; height: 42px; flex-shrink: 0; }
  /* 2.2: contrast edges so dark (or on light themes, white) filament stays visible */
  svg.spool .spool-edge { stroke: color-mix(in srgb, var(--u1-on) 45%, transparent); }
  svg.spool .spool-hub { stroke: color-mix(in srgb, var(--u1-on) 35%, transparent); stroke-width: 1.2; }
  .head-name { font-weight: 600; font-size: 14px; }
  .head-mat { font-size: 11px; color: var(--u1-on-variant); }
  .head-temp { font-family: var(--u1-num); font-size: var(--u1-fs-value); font-weight: 500; font-variant-numeric: tabular-nums; }
  .head-temp .tgt { font-size: 12px; color: var(--u1-on-variant); }
  .mini { display: flex; justify-content: space-between; font-size: 11px; color: var(--u1-on-variant); }
  .pill {
    align-self: flex-start; font-size: 10px; font-weight: 700; letter-spacing: .06em;
    padding: 2px 8px; border-radius: var(--u1-r-full);
    background: color-mix(in srgb, var(--u1-ok) 20%, transparent); color: var(--u1-ok);
  }
  .pill[data-empty="1"] { background: color-mix(in srgb, var(--u1-error) 18%, transparent); color: var(--u1-error); }

  /* ── Sliders ─────────────────────────────────────────────────────────── */
  .ctl { display: flex; flex-direction: column; gap: 6px; }
  .ctl-row { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
  .ctl-val { font-family: var(--u1-num); font-size: var(--u1-fs-body); font-weight: 500; font-variant-numeric: tabular-nums; }
  input[type="range"] {
    -webkit-appearance: none; appearance: none; width: 100%;
    height: var(--ha-slider-track-size, 8px);
    border-radius: var(--u1-r-full);
    background: var(--ha-slider-track-color, var(--u1-panel-highest));
    outline: none; margin: 6px 0;
  }
  input[type="range"]::-webkit-slider-thumb {
    -webkit-appearance: none; appearance: none;
    width: 18px; height: 18px; border-radius: 50%;
    background: var(--u1-primary); border: none; cursor: pointer;
    box-shadow: var(--u1-elev1);
    transition: transform var(--u1-motion);
  }
  input[type="range"]::-webkit-slider-thumb:active { transform: scale(1.25); }
  input[type="range"]::-moz-range-thumb {
    width: 18px; height: 18px; border-radius: 50%;
    background: var(--u1-primary); border: none; cursor: pointer;
  }
  input[type="range"]:focus-visible { outline: 3px solid var(--u1-primary); outline-offset: 4px; }
  .presets { display: flex; gap: 6px; flex-wrap: wrap; }
  .presets .preset { flex: 1 1 0; min-width: 0; padding: 0 4px; white-space: nowrap; }
  .ctl.locked input[type="range"] { pointer-events: none; opacity: .45; }
  .ctl.locked .presets { opacity: .6; }
  button.lock-btn { cursor: pointer; box-shadow: none; gap: 4px; }
  button.lock-btn ha-icon { --mdc-icon-size: 18px; }
  button.lock-btn[aria-pressed="true"] { background: color-mix(in srgb, var(--u1-warn) 22%, transparent); color: var(--u1-warn); border-color: transparent; }
  .preset {
    height: 36px; padding: 0 12px; font-size: 13px; font-variant-numeric: tabular-nums;
    border-radius: var(--u1-r-s);
    background: transparent; border: 1px solid var(--u1-outline); color: var(--u1-on-variant);
  }
  .preset:hover { background: var(--u1-panel-highest); color: var(--u1-on); }
  .preset[aria-pressed="true"] { border-color: var(--u1-primary); color: var(--u1-primary); background: color-mix(in srgb, var(--u1-primary) 12%, transparent); }

  /* ── List ────────────────────────────────────────────────────────────── */
  .rows { display: flex; flex-direction: column; }
  .row {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: 9px 0; border-bottom: 1px solid var(--u1-outline);
    font-size: var(--md-sys-typescale-body-medium-size, 14px);
  }
  .row:last-child { border-bottom: none; }
  .row .k { color: var(--u1-on-variant); min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  /* 2.2.1: a long value (paxx12 version) wraps instead of cutting the name to "Firmw…" */
  .row .k { max-width: 60%; flex-shrink: 0; }
  .row .v { font-family: var(--u1-num); font-variant-numeric: tabular-nums; text-align: right; min-width: 0; overflow-wrap: anywhere; }

  details { border-radius: var(--u1-r-m); }
  details > summary {
    list-style: none; cursor: pointer; display: flex; align-items: center; gap: 8px;
    padding: 4px 0; color: var(--u1-on-variant);
    font-size: var(--md-sys-typescale-title-small-size, 14px);
    font-weight: var(--md-sys-typescale-title-small-weight, 500);
  }
  details > summary::-webkit-details-marker { display: none; }
  details > summary ha-icon { --mdc-icon-size: 18px; transition: transform var(--u1-motion); }
  details[open] > summary ha-icon.caret { transform: rotate(180deg); }
  /* 2.4.0b4: the caret always sits at the right end, so every fold reads as "tap to open" */
  details > summary ha-icon.caret { margin-left: auto; color: var(--u1-on-variant); flex-shrink: 0; }
  /* 2.4.0b4: rows that open something get a chevron that is visible on touch, not only on hover */
  ha-icon.row-go { --mdc-icon-size: 18px; color: var(--u1-on-variant); flex-shrink: 0; margin-left: auto; }
  .head-card-top ha-icon.row-go { align-self: center; }
  .spool-top ha-icon.row-go { margin-left: 2px; --mdc-icon-size: 16px; }
  /* 2.4.0b4: panel heads with buttons wrap instead of running out of the card */
  .panel-head { flex-wrap: wrap; row-gap: 6px; }
  .panel-head .panel-acts { margin-left: auto; display: flex; gap: 6px; flex-wrap: wrap; justify-content: flex-end; }
  @container u1 (max-width: 520px) {
    .panel-head .panel-acts { margin-left: 0; width: 100%; justify-content: flex-start; }
  }
  details > .body { padding-top: 10px; }

  .switches { display: flex; gap: 6px; flex-wrap: wrap; }

  /* ── Files ───────────────────────────────────────────────────────────── */
  .files { display: grid; grid-template-columns: repeat(auto-fill, minmax(116px, 1fr)); gap: 10px; }
  button.file {
    height: auto; padding: 8px; flex-direction: column; gap: 6px;
    border-radius: var(--u1-r-m);
    background: var(--u1-panel-high); color: var(--u1-on);
    text-align: center; min-width: 0;
  }
  button.file:hover { background: var(--u1-panel-highest); }
  .file-thumb {
    width: 100%; aspect-ratio: 1 / 1;
    display: flex; align-items: center; justify-content: center;
    border-radius: var(--u1-r-s);
    background: var(--md-sys-color-surface-container-lowest, rgba(0,0,0,.25));
    overflow: hidden;
  }
  .file-thumb img { width: 100%; height: 100%; object-fit: contain; }
  .tsvg { width: 100%; height: auto; display: block; }
  .tsvg .tgrid { stroke: var(--u1-outline); stroke-width: .5; opacity: .5; }
  .tsvg .tax { font-size: 8px; fill: var(--u1-on-variant); font-family: var(--u1-num); }
  .tlegend { display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 12px; color: var(--u1-on-variant); margin-top: 4px; }
  .tlegend i { display: inline-block; width: 10px; height: 3px; border-radius: 2px; margin-right: 5px; vertical-align: middle; }
  button.tleg { all: unset; cursor: pointer; display: inline-flex; align-items: center; padding: 2px 4px; border-radius: var(--u1-r-s); font: inherit; color: inherit; }
  button.tleg:hover { background: color-mix(in srgb, var(--u1-on) 8%, transparent); }
  button.tleg:focus-visible { outline: 2px solid var(--u1-primary); }
  button.tleg[aria-pressed="false"] { opacity: .45; text-decoration: line-through; }
  .mesh { display: flex; flex-direction: column; align-items: center; }
  .mesh-svg { width: 100%; max-width: 520px; height: auto; display: block; margin-inline: auto; }
  .mesh-svg .tax { font-size: 9px; fill: var(--u1-on-variant); font-family: var(--u1-num); }
  .mesh-cell { fill: var(--u1-panel-high); }
  .mesh-val { font-size: 9.5px; font-weight: 600; fill: var(--u1-on); font-variant-numeric: tabular-nums; letter-spacing: -.2px; }
  .mesh-val.strong { fill: #fff; }
  .mesh .tlegend i { height: 10px; width: 10px; opacity: .7; }
  /* 2.7: measured at, download, earlier measurements */
  .mesh-foot { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; margin-top: 10px; }
  .mesh-dl { display: inline-flex; gap: 8px; margin-left: auto; }
  .mesh-dl button { height: 32px; padding: 0 14px; }
  .mesh-older { margin-top: 6px; }
  .mesh-older summary { cursor: pointer; padding: 4px 0; }
  .mesh-list { display: flex; flex-direction: column; gap: 2px; padding-top: 4px; }
  .mesh-row { display: flex; justify-content: space-between; gap: 12px; font-size: 13px; font-variant-numeric: tabular-nums;
    padding: 4px 0; border-bottom: 1px solid color-mix(in srgb, var(--u1-outline) 40%, transparent); }
  .con-log {
    max-height: 220px; min-height: 64px; overflow-y: auto; padding: 8px 10px; border-radius: var(--u1-r-s);
    background: var(--u1-panel-high); font-size: 12px; line-height: 1.45; overflow-wrap: anywhere;
    user-select: text; -webkit-user-select: text;
  }
  .con-entry + .con-entry { margin-top: 6px; }
  .con-cmd { color: var(--u1-primary); display: flex; align-items: flex-start; gap: 6px; }
  .con-cmd > span { flex: 1 1 auto; min-width: 0; }
  button.con-copy1 {
    flex-shrink: 0; width: 28px; height: 22px; min-height: 0; padding: 0; border: 0; border-radius: var(--u1-r-s);
    background: transparent; color: var(--u1-on-variant); cursor: pointer; display: inline-flex; align-items: center; justify-content: center;
  }
  button.con-copy1 ha-icon { --mdc-icon-size: 14px; }
  button.con-copy1:hover, button.con-copy1:focus-visible { background: var(--u1-panel); color: var(--u1-primary); }
  button.con-copy ha-icon { --mdc-icon-size: 14px; }
  .con-line { color: var(--u1-on-variant); white-space: pre-wrap; }
  .con-err { color: var(--u1-error); }
  .con-form { display: flex; gap: 8px; }
  .con-form input {
    flex: 1 1 auto; min-width: 0; height: 40px; padding: 0 10px; border-radius: var(--u1-r-s);
    border: 1px solid var(--u1-outline); background: var(--u1-panel-high); color: var(--u1-on);
    font-family: var(--u1-mono); font-size: 14px;
  }
  .con-form input:focus-visible { outline: 2px solid var(--u1-primary); outline-offset: 1px; }
  .con-form.locked input, .con-form.locked button { opacity: .5; }
  .weigh-form { display: flex; flex-direction: column; gap: 6px; margin-top: 6px; }
  .weigh-form > label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--u1-on-variant); }
  .weigh-form label.check { flex-direction: row; align-items: center; gap: 6px; }
  .weigh-row { display: flex; align-items: center; gap: 8px; }
  .weigh-row input { flex: 1 1 auto; min-width: 0; height: 40px; padding: 0 10px; border-radius: var(--u1-r-s);
    border: 1px solid var(--u1-outline); background: var(--u1-panel-high); color: var(--u1-on); font-family: var(--u1-num); font-size: 14px; }
  .head-change { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
  .head-change .t-label { display: inline-flex; align-items: center; gap: 6px; }
  .head-change .t-label ha-icon { --mdc-icon-size: 18px; }
  button.busy { opacity: .6; cursor: progress; }
  .ftools { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  .ftools input[type=search], .ftools select {
    flex: 1 1 140px; min-width: 0; height: 36px; padding: 0 10px; border-radius: var(--u1-r-s);
    border: 1px solid var(--u1-outline); background: var(--u1-panel-high); color: var(--u1-on); font: inherit;
  }
  .ftools select { flex: 0 0 auto; }
  /* 2.7: search box with icon and clear button; hidden tiles really disappear
     (button { display: inline-flex } would otherwise override [hidden]) */
  .fsearch-box { position: relative; flex: 1 1 160px; min-width: 0; display: flex; align-items: center; }
  .fsearch-box > ha-icon { position: absolute; left: 9px; --mdc-icon-size: 18px; color: var(--u1-on-variant); pointer-events: none; }
  .ftools .fsearch-box input[type=search] { flex: 1 1 auto; padding: 0 36px 0 32px; }
  .ftools .fsearch-box input[type=search]::-webkit-search-cancel-button { display: none; }
  .fsearch-box [data-fclear] { position: absolute; right: 2px; height: 32px; width: 32px; min-width: 32px; padding: 0; }
  .fsearch-box [data-fclear][hidden] { display: none; }
  button.file[hidden] { display: none; }
  button.file.old .file-thumb ha-icon { --mdc-icon-size: 32px; opacity: .7; }
  .fcount[hidden] { display: none; }
  .fchips { display: flex; gap: 6px; flex-wrap: wrap; }
  .files-more { display: flex; flex-direction: column; gap: 8px; }
  dialog.u1photo { padding: 0; border: 0; background: transparent; max-width: 96vw; max-height: 92vh; overflow: visible; }
  dialog.u1photo::backdrop { background: rgba(0,0,0,.8); }
  dialog.u1photo img { display: block; max-width: 96vw; max-height: 92vh; border-radius: var(--u1-r-m); object-fit: contain; cursor: zoom-out; }
  dialog.u1photo .photo-close { position: absolute; top: 8px; right: 8px; background: rgba(0,0,0,.55); color: #fff; }
  .hist-photo { width: 44px; height: 44px; border-radius: var(--u1-r-s); object-fit: cover; flex-shrink: 0; display: block; }
  /* 2.4.0b4: history rows open the print details – chevron and a small magnifier on the photo */
  .hist[data-hist] { cursor: pointer; }
  /* 2.5: material table title with the year chips */
  .mat-head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; margin: 8px 0 4px; }
  .mat-years { margin-left: auto; }
  .hist[data-hist]:focus-visible { outline: 2px solid var(--u1-primary); outline-offset: 2px; border-radius: var(--u1-r-s); }
  .hist-photo-wrap { position: relative; flex-shrink: 0; }
  .hist-zoom { position: absolute; right: -4px; bottom: -4px; --mdc-icon-size: 16px; padding: 2px; border-radius: 50%;
    background: var(--u1-panel-highest); color: var(--u1-on-variant); }
  .hist-big { border-radius: var(--u1-r-m); overflow: hidden; background: #000; display: flex; justify-content: center; }
  .hist-big img { max-width: 100%; max-height: 50vh; object-fit: contain; display: block; }
  dialog.u1hist .dlg-actions { flex-wrap: wrap; }
  .runout { font-size: 11px; color: var(--u1-warn); }
  .selftest-wrap { display: flex; flex-direction: column; gap: 8px; padding-top: 10px; align-items: flex-start; }
  .selftest { display: flex; flex-direction: column; gap: 4px; }
  .selftest .st { display: flex; gap: 8px; align-items: baseline; font-size: 13px; }
  .selftest .st b { width: 16px; flex-shrink: 0; text-align: center; }
  .mat-table { width: 100%; border-collapse: collapse; font-size: 13px; }
  .mat-table td, .mat-table th { padding: 4px 6px; text-align: right; border-bottom: 1px solid color-mix(in srgb, var(--u1-outline) 40%, transparent); }
  .mat-table td:first-child, .mat-table th:first-child { text-align: left; }
  .mat-table th { font-weight: 500; color: var(--u1-on-variant); font-size: 11px; }
  .colors { display: flex; flex-wrap: wrap; gap: 6px; }
  .colors span { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--u1-on-variant); }
  .colors i { width: 14px; height: 14px; border-radius: 50%; border: 1px solid var(--u1-outline); display: inline-block; }
  /* Dark thumbnail (black part) -> light background, very light -> dark background */
  .file-thumb, .dlg-thumb, .hist-thumb, .thumb { transition: background var(--u1-motion); }
  [data-tone-bg="dark"] { background: #d4d6dc !important; }
  [data-tone-bg="light"] { background: #24262c !important; }
  /* File name in the camera thumbnail: text colour matching the recoloured background */
  .thumb[data-tone-bg="dark"] span { color: #2b2d33; }
  .thumb[data-tone-bg="light"] span { color: #d4d6dc; }
  .file-thumb ha-icon { --mdc-icon-size: 32px; color: var(--u1-on-variant); }
  .file-name {
    font-size: 12px; font-weight: 500; line-height: 1.3;
    max-width: 100%; overflow: hidden; text-overflow: ellipsis;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
    white-space: normal; word-break: break-word;
  }
  .file-meta { font-size: 11px; color: var(--u1-on-variant); font-family: var(--u1-num); }

  .file-dots { display: flex; gap: 3px; justify-content: center; flex-wrap: wrap; }
  .file-dots i { width: 10px; height: 10px; border-radius: 50%; box-shadow: inset 0 0 0 1px rgba(0,0,0,.25); }
  .head-vendor { font-size: 11px; color: var(--u1-on-variant); opacity: .8; }
  .spool-line {
    all: unset; box-sizing: border-box; cursor: pointer; display: flex; flex-direction: column; gap: 4px;
    width: 100%; padding: 6px 8px; border-radius: 10px; background: var(--u1-panel-highest);
    font-size: 11px; color: var(--u1-on-variant);
  }
  /* 2.7 (#43): scan button below the spool line (beside it, the name had no room on a phone) */
  .spool-row { display: flex; flex-direction: column; gap: 4px; width: 100%; }
  .spool-scan { all: unset; box-sizing: border-box; cursor: pointer; width: 100%; min-height: 40px; padding: 4px 8px; display: flex;
    align-items: center; gap: 6px; border-radius: 10px; background: var(--u1-panel-highest); color: var(--u1-on-variant); font-size: 11px; }
  .spool-scan ha-icon { --mdc-icon-size: 18px; flex: none; }
  .spool-scan:hover { outline: 1px solid var(--u1-outline); }
  .spool-scan:focus-visible { outline: 2px solid var(--u1-primary); }
  /* 2.7: load/unload several heads – own row under the title, same width for both */
  .panel-head .fil-btns { width: 100%; display: flex; gap: 8px; }
  .panel-head .fil-btns button.chip.sm { flex: 1 1 0; justify-content: center; max-width: 220px; }
  .fil-btns button[disabled] { opacity: .45; cursor: default; }
  .fil-list { display: flex; flex-direction: column; gap: 6px; }
  .fil-row { display: flex; align-items: center; gap: 12px; min-height: 48px; padding: 8px 12px; border-radius: 12px;
             background: var(--u1-surface-2, color-mix(in srgb, var(--u1-on) 6%, transparent)); }
  label.fil-row { cursor: pointer; }
  .fil-row[data-state="blocked"] { cursor: default; }
  .fil-row[data-state="blocked"] b, .fil-row[data-state="blocked"] .spool-dot { opacity: .5; }
  .fil-row input { width: 20px; height: 20px; margin: 0; flex: none; accent-color: var(--u1-primary); }
  .fil-what { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 2px; }
  .fil-note { white-space: normal; }
  .fil-state { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; flex: none; }
  .fil-state ha-icon { --mdc-icon-size: 18px; }
  .fil-row[data-state="running"] { outline: 1.5px solid var(--u1-primary); }
  .fil-row[data-state="done"] .fil-state { color: var(--u1-ok); }
  .fil-row[data-state="error"] .fil-state { color: var(--u1-error, var(--u1-warn)); }
  dialog.u1fil .dlg-actions { flex-wrap: wrap; }
  .spool-later { font-size: 11px; opacity: .85; }
  .spool-line:hover { outline: 1px solid var(--u1-outline); }
  .spool-line:focus-visible { outline: 2px solid var(--u1-primary); }
  .spool-line[data-none] { flex-direction: row; align-items: center; gap: 6px; }
  .spool-line ha-icon { --mdc-icon-size: 16px; }
  .spool-top { display: flex; gap: 6px; align-items: baseline; min-width: 0; }
  .spool-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--u1-on); }
  .spool-rest { font-family: var(--u1-num); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .spool-track { height: 4px; border-radius: 2px; background: color-mix(in srgb, var(--u1-outline) 40%, transparent); overflow: hidden; }
  .spool-track i { display: block; height: 100%; background: var(--u1-primary); border-radius: 2px; }
  .spool-line[data-low="1"] .spool-track i { background: var(--u1-warn); }
  .spool-line[data-low="1"] .spool-rest { color: var(--u1-warn); }
  .slot-rest { font-size: 10px; opacity: .75; font-variant-numeric: tabular-nums; }
  .dlg-error[hidden] { display: none; }
  .spool-list { display: flex; flex-direction: column; gap: 6px; max-height: 55vh; overflow: auto; }
  .spool-opt {
    all: unset; box-sizing: border-box; cursor: pointer; display: flex; align-items: center; gap: 10px;
    padding: 10px 12px; border-radius: 12px; border: 1px solid color-mix(in srgb, var(--u1-outline) 50%, transparent);
  }
  .spool-opt[aria-pressed="true"] { border-color: var(--u1-primary); background: color-mix(in srgb, var(--u1-primary) 14%, transparent); }
  .spool-opt:hover { border-color: var(--u1-outline); }
  .spool-opt:focus-visible { outline: 2px solid var(--u1-primary); }
  .spool-opt ha-icon { --mdc-icon-size: 20px; color: var(--u1-on-variant); }
  .spool-opt-text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .spool-opt-text > span:first-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .stock { display: flex; flex-direction: column; gap: 10px; }
  .stock-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(280px, 100%), 1fr)); gap: 8px; }
  .stock-row[hidden], .stock-list[hidden] { display: none; }
  /* 2.4.0b4: sort and group by location; a group spans the whole grid and repeats it inside */
  .map-alt { grid-column: 1 / -1; justify-self: start; display: inline-flex; align-items: center; gap: 6px; }
  .map-alt ha-icon { --mdc-icon-size: 16px; }
  .stock-view { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .stock-sort { display: inline-flex; align-items: center; gap: 6px; }
  .stock-sort ha-icon { --mdc-icon-size: 18px; color: var(--u1-on-variant); }
  .stock-sort select { font: inherit; min-height: 32px; padding: 4px 8px; border-radius: 8px; color: var(--u1-on);
    background: transparent; border: 1px solid var(--u1-outline); }
  .stock-grp { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(auto-fill, minmax(min(280px, 100%), 1fr)); gap: 8px; }
  .stock-grp[hidden] { display: none; }
  .stock-grp-h { grid-column: 1 / -1; display: flex; align-items: center; gap: 6px; font-weight: 500; margin-top: 4px;
    color: var(--u1-on-variant); }
  .stock-grp-h ha-icon { --mdc-icon-size: 16px; }
  [data-headpick] { height: auto; min-height: 36px; gap: 6px; }
  [data-headpick] .t-label { font-size: 11px; }
  .stock-row { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 12px;
    border: 1px solid color-mix(in srgb, var(--u1-outline) 50%, transparent); }
  .stock-row .spool-track { margin-top: 4px; }
  .stock-row[data-low="1"] .spool-rest { color: var(--u1-warn); }
  .stock-row[data-low="1"] .spool-track i { background: var(--u1-warn); }
  .stock-search { font: inherit; padding: 8px 12px; border-radius: 10px; color: var(--u1-on); background: transparent;
    border: 1px solid color-mix(in srgb, var(--u1-outline) 60%, transparent); }
  .stock-chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .head-form .wide { grid-column: 1 / -1; }
  .head-form .suggest { display: flex; flex-direction: column; gap: 6px; max-height: 240px; overflow: auto; }
  .head-form .suggest[hidden], .head-form .picked[hidden] { display: none; }
  .head-form .picked { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--u1-on-variant); }
  .head-form .picked ha-icon { --mdc-icon-size: 18px; color: var(--u1-primary); }
  .head-form .picked .chip { margin-left: auto; }
  .spool-dot { width: 18px; height: 18px; border-radius: 50%; background: var(--fil); flex-shrink: 0;
    box-shadow: inset 0 0 0 1.5px color-mix(in srgb, var(--u1-on) 45%, transparent); }
  .rfid {
    font-size: 9px; font-weight: 700; letter-spacing: .08em; vertical-align: middle;
    padding: 1px 5px; border-radius: var(--u1-r-full);
    background: var(--u1-primary-container); color: var(--u1-on-primary-container);
  }

  /* ── Print dialog ────────────────────────────────────────────────────── */
  dialog.u1dlg {
    border: none; padding: 0; margin: auto;
    width: min(640px, calc(100vw - 24px)); max-height: calc(100vh - 32px);
    border-radius: var(--u1-r-xl);
    background: var(--u1-panel-high); color: var(--u1-on);
    box-shadow: var(--md-sys-elevation-level3, 0 8px 24px rgba(0,0,0,.4));
  }
  dialog.u1dlg::backdrop { background: rgba(0,0,0,.5); }
  .dlg { padding: 22px; display: flex; flex-direction: column; gap: 12px; }
  .dlg-head { display: flex; gap: 14px; align-items: center; }
  .dlg-thumb {
    width: 72px; height: 72px; flex-shrink: 0; border-radius: var(--u1-r-m); overflow: hidden;
    display: flex; align-items: center; justify-content: center;
    background: var(--md-sys-color-surface-container-lowest, rgba(0,0,0,.25));
  }
  .dlg-thumb img { width: 100%; height: 100%; object-fit: contain; }
  .dlg-file-actions { display: flex; gap: 2px; margin: 2px 0 0 -8px; }
  .dlg-thumb ha-icon { --mdc-icon-size: 32px; color: var(--u1-on-variant); }
  .dlg-title {
    font-size: var(--md-sys-typescale-headline-small-size, 22px); line-height: 1.25;
    overflow: hidden; text-overflow: ellipsis; display: -webkit-box;
    -webkit-line-clamp: 2; -webkit-box-orient: vertical; word-break: break-word;
  }
  .dlg-sec {
    margin-top: 6px; font-size: 11px; font-weight: 700; letter-spacing: .12em;
    text-transform: uppercase; color: var(--u1-on-variant);
  }
  .map { display: flex; flex-direction: column; gap: 8px; }
  .map-row {
    display: grid; grid-template-columns: minmax(120px, 1fr) auto; gap: 8px 12px; align-items: center;
    padding: 10px 12px; border-radius: var(--u1-r-l); background: var(--u1-panel);
  }
  .map-row[data-issue="error"] { box-shadow: inset 0 0 0 1px var(--u1-error); }
  .map-row[data-issue="warn"] { box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--u1-warn) 70%, transparent); }
  .map-src { display: flex; gap: 10px; align-items: center; min-width: 0; }
  .map-src-text { min-width: 0; }
  .map-type { font-weight: 600; }
  .map-src .t-label { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .fil-badge {
    width: 30px; height: 30px; flex-shrink: 0; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 13px; font-weight: 700; background: var(--fil);
    color: var(--on-fil, #fff);
    box-shadow: inset 0 0 0 1px rgba(0,0,0,.3);
  }
  .map-slots { display: flex; gap: 6px; flex-wrap: wrap; justify-content: flex-end; }
  button.slot-btn {
    height: auto; width: 64px; padding: 6px 4px; flex-direction: column; gap: 2px;
    border-radius: var(--u1-r-m); background: var(--u1-panel-high);
    box-shadow: inset 0 0 0 1px var(--u1-outline);
  }
  button.slot-btn .spool { width: 26px; height: 26px; }
  button.slot-btn[aria-pressed="true"] {
    background: var(--u1-primary-container); color: var(--u1-on-primary-container);
    box-shadow: inset 0 0 0 2px var(--u1-primary);
  }
  button.slot-btn[data-empty="1"] { opacity: .55; }
  .slot-no { font-size: 12px; font-weight: 700; }
  .slot-type { font-size: 10px; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .map-issue {
    grid-column: 1 / -1; display: flex; gap: 6px; align-items: center;
    font-size: 12px; color: var(--u1-warn);
  }
  .map-row[data-issue="error"] .map-issue { color: var(--u1-error); }
  .map-issue ha-icon { --mdc-icon-size: 16px; }
  .chks { display: flex; gap: 6px 18px; flex-wrap: wrap; }
  label.chk { display: inline-flex; gap: 8px; align-items: center; cursor: pointer; font-size: 14px; }
  label.chk input { width: 18px; height: 18px; accent-color: var(--u1-primary); }
  label.chk.confirm {
    margin-top: 6px; padding: 10px 12px; border-radius: var(--u1-r-m);
    background: color-mix(in srgb, var(--u1-warn) 12%, transparent);
  }
  .dlg-error {
    display: flex; gap: 8px; align-items: flex-start; padding: 10px 12px;
    border-radius: var(--u1-r-m); background: var(--u1-error-container); color: var(--u1-on-error-container);
    font-size: 13px; line-height: 1.4;
  }
  .dlg-error ha-icon { --mdc-icon-size: 18px; flex-shrink: 0; }
  /* State accent: thin frame in the theme colour of the state (option state_accent) */
  ha-card[data-accent] { transition: box-shadow var(--u1-motion); }
  ha-card[data-accent="active"] { box-shadow: 0 0 0 2px color-mix(in srgb, var(--u1-primary) 70%, transparent), 0 0 22px -4px color-mix(in srgb, var(--u1-primary) 45%, transparent); }
  ha-card[data-accent="warn"]   { box-shadow: 0 0 0 2px color-mix(in srgb, var(--u1-warn) 75%, transparent), 0 0 22px -4px color-mix(in srgb, var(--u1-warn) 45%, transparent); }
  ha-card[data-accent="error"]  { box-shadow: 0 0 0 2px color-mix(in srgb, var(--u1-error) 80%, transparent), 0 0 22px -4px color-mix(in srgb, var(--u1-error) 50%, transparent); }
  ha-card[data-accent="ok"]     { box-shadow: 0 0 0 2px color-mix(in srgb, var(--u1-ok) 70%, transparent); }

  /* Head details */
  .head-card-top[data-headopen] { cursor: pointer; border-radius: var(--u1-r-m); }
  .head-card-top[data-headopen]:hover .head-name { color: var(--u1-primary); }
  .head-tags { display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap; }
  .head-tags .pill { margin: 0; align-self: center; }
  button.head-info {
    height: 28px; padding: 0 10px 0 8px; gap: 4px; font-size: 12px;
    background: var(--u1-primary-container); color: var(--u1-on-primary-container); box-shadow: none; }
  button.head-info:hover { background: color-mix(in srgb, var(--u1-on-primary-container) 12%, var(--u1-primary-container)); }
  button.head-info ha-icon { --mdc-icon-size: 16px; }
  .spool-dot.big { width: 32px; height: 32px; box-shadow: inset 0 0 0 1.5px color-mix(in srgb, var(--u1-on) 45%, transparent); }
  .head-sub { margin: 12px 0 4px; }
  .head-rfid .row { padding: 4px 0; }
  .head-form { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }
  .head-form label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--u1-on-variant); }
  .head-form label.check { flex-direction: row; align-items: center; grid-column: 1 / -1; color: var(--u1-on); font-size: 13px; }
  .head-form select, .head-form input:not([type="checkbox"]) {
    font: inherit; font-size: 14px; color: var(--u1-on); background: var(--u1-panel-high);
    border: 1px solid var(--u1-outline); border-radius: var(--u1-r-s); padding: 8px; min-height: 38px; box-sizing: border-box; }
  .head-form input[type="color"] { padding: 2px; cursor: pointer; }
  .head-form .dlg-error, .head-form .dlg-actions { grid-column: 1 / -1; }
  /* 2.4: textarea like the inputs; collapsed "more details" in the new spool form */
  .head-form textarea { font: inherit; font-size: 14px; color: var(--u1-on); background: var(--u1-panel-high); resize: vertical;
    border: 1px solid var(--u1-outline); border-radius: var(--u1-r-s); padding: 8px; box-sizing: border-box; }
  .head-form .more-fields { display: flex; flex-direction: column; gap: 8px;
    border: 1px solid var(--u1-outline); border-radius: var(--u1-r-m); padding: 0 12px; }
  .head-form .more-fields[open] { padding-bottom: 12px; }
  .head-form .more-fields > summary { min-height: 44px; font-size: 14px; font-weight: 500; color: var(--u1-on); gap: 8px; }
  .head-form .more-fields > summary ha-icon:first-child { color: var(--u1-primary); }
  .head-form .more-fields[open] > summary .t-label { display: none; }
  .head-form .more-fields > .head-form { margin-top: 8px; }
  /* 2.4.0b3: own Spoolman fields – ranges as two boxes, multi-choice lists not too tall */
  .head-form .range-in { display: flex; align-items: center; gap: 6px; }
  .head-form .range-in input { flex: 1; min-width: 0; }
  .head-form select[multiple] { min-height: 76px; }
  /* 2.4: spool details – actions wrap on narrow screens */
  dialog.u1spool .dlg-actions { flex-wrap: wrap; }
  /* 2.4.0b2: label preview (white paper look, scrolls with many labels) */
  .label-preview { width: 100%; height: min(50vh, 360px); border: 1px solid var(--u1-outline); border-radius: var(--u1-r-s); background: #fff; }
  .stock-row { cursor: pointer; }
  .stock-row:focus-visible { outline: 2px solid var(--u1-primary); outline-offset: 2px; }
  .stock-row [data-emptyarch] { flex: none; }
  .chip-row { display: inline-flex; gap: 6px; flex-wrap: wrap; justify-content: flex-end; }
  /* 2.5.0b3 (#22): AI detection – sensitivity chips and on/off chip in one line */
  .row .k.defect-k { white-space: normal; max-width: 75%; } /* two-line label, not cut off */
  .rows .chip[data-prefset], .rows .chip[data-prefsen], .rows .chip[data-defectsen] { height: 28px; padding: 0 12px; font-size: 12px; cursor: pointer; box-shadow: none; }
  .rows .chip[aria-pressed="true"], .rows .chip.sel { background: var(--u1-primary-container); color: var(--u1-on-primary-container); border-color: transparent; }
  .dlg-actions { display: flex; gap: 10px; justify-content: flex-end; margin-top: 6px; }
  /* ── Settings (2.0) ─────────────────────────────────────────────────── */
  dialog.u1settings { width: min(760px, calc(100vw - 24px)); }
  .cfg-dlg { padding-bottom: 0; }
  .cfg-list { display: flex; flex-direction: column; gap: 8px; }
  .cfg-sec { border-radius: var(--u1-r-l); background: var(--u1-panel); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--u1-outline) 45%, transparent); }
  .cfg-sec > summary {
    list-style: none; cursor: pointer; display: flex; align-items: center; gap: 12px; padding: 12px 14px; }
  .cfg-sec > summary::-webkit-details-marker { display: none; }
  .cfg-sec > summary .caret { transition: transform .2s; color: var(--u1-on-variant); }
  .cfg-sec[open] > summary .caret { transform: rotate(180deg); }
  .cfg-sum { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .cfg-sum .t-label { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .cfg-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--u1-primary); flex-shrink: 0; }
  .cfg-body { padding: 0 14px 14px; display: flex; flex-direction: column; gap: 4px; }
  .cfg-row {
    display: grid; grid-template-columns: minmax(0, 1fr) minmax(180px, 260px); gap: 6px 16px; align-items: start;
    padding: 10px 0; border-top: 1px solid color-mix(in srgb, var(--u1-outline) 40%, transparent); }
  .cfg-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; font-size: 14px; }
  .cfg-ctl { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
  .cfg-ctl input:not([type="checkbox"]), .cfg-ctl select, .cfg-maint input {
    font: inherit; font-size: 14px; color: var(--u1-on); background: var(--u1-panel-high); width: 100%;
    border: 1px solid var(--u1-outline); border-radius: var(--u1-r-s); padding: 8px; min-height: 38px; box-sizing: border-box; }
  .cfg-num { display: flex; align-items: center; gap: 6px; }
  .cfg-num input { min-width: 0; }
  .cfg-now { font-size: 12px; color: var(--u1-on-variant); overflow-wrap: anywhere; }
  .cfg-bool { grid-template-columns: minmax(0, 1fr) auto; cursor: pointer; }
  .cfg-bool input { width: 20px; height: 20px; accent-color: var(--u1-primary); margin-top: 2px; }
  .cfg-multi { display: flex; flex-direction: column; gap: 6px; }
  .cfg-chk { display: flex; gap: 8px; align-items: center; font-size: 14px; min-width: 0; }
  .cfg-chk span { min-width: 0; overflow-wrap: anywhere; }
  .cfg-more > summary { cursor: pointer; color: var(--u1-primary); font-size: 13px; padding: 6px 0; gap: 6px; }
  .cfg-more > summary ha-icon { --mdc-icon-size: 18px; }
  .cfg-more[open] { display: flex; flex-direction: column; gap: 6px; }
  .cfg-chk input { accent-color: var(--u1-primary); width: 18px; height: 18px; }
  .cfg-maint { display: grid; grid-template-columns: minmax(0, 1fr) 110px 110px; gap: 8px; align-items: center; padding: 4px 0; font-size: 14px; }
  .cfg-maint-head { padding-top: 8px; font-size: 12px; }
  .cfg-maint-head span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .cfg-foot {
    position: sticky; bottom: 0; margin: 0 -22px; padding: 10px 22px 16px; background: var(--u1-panel-high);
    border-top: 1px solid color-mix(in srgb, var(--u1-outline) 40%, transparent); display: flex; flex-direction: column; gap: 6px; }
  .cfg-foot .dlg-actions { margin-top: 0; }
  @media (max-width: 560px) {
    .cfg-row:not(.cfg-bool) { grid-template-columns: 1fr; }
    .cfg-maint { grid-template-columns: minmax(0, 1fr) 84px 84px; font-size: 13px; }
  }
  .dlg-actions button { min-width: 120px; }
  ha-icon.spin { animation: u1spin 1s linear infinite; }
  ha-icon.spin-slow { animation: pulse 2s ease-in-out infinite; }

  /* ── Power switch ────────────────────────────────────────────────────── */
  button.chip.pwr { cursor: pointer; box-shadow: none; padding: 0 12px; min-width: 0; height: 32px; }
  button.chip.pwr[disabled] { opacity: 1; }
  button.chip.pwr span { font-family: var(--u1-num); font-variant-numeric: tabular-nums; }
  .chip.sm { height: 24px; padding: 0 8px; font-size: 12px; }
  /* buttons in panel heads (lock, display touch …): at least 36 px high, a 44 px touch target */
  .panel-head button.chip.sm { height: 36px; padding: 0 14px; font-size: 13px; gap: 6px; position: relative; }
  .panel-head button.chip.sm ha-icon { --mdc-icon-size: 18px; }
  .panel-head button.chip.sm::after { content: ""; position: absolute; inset: -4px; }
  .offline button { margin-top: 6px; }
  .dlg-note {
    display: flex; gap: 10px; align-items: flex-start; padding: 10px 12px;
    border-radius: var(--u1-r-m); font-size: 13px;
    background: var(--u1-primary-container); color: var(--u1-on-primary-container);
  }
  .dlg-note[data-tone="error"] { background: var(--u1-error-container); color: var(--u1-on-error-container); }
  .dlg-note[data-tone="warn"] { background: color-mix(in srgb, var(--u1-warn) 18%, transparent); color: var(--u1-on); }
  .dlg-note[data-tone="warn"] ha-icon { color: var(--u1-warn); }
  .dlg-note ha-icon { --mdc-icon-size: 18px; flex-shrink: 0; }

  /* ── History ─────────────────────────────────────────────────────────── */
  .hist-list { display: flex; flex-direction: column; }
  .hist {
    display: flex; align-items: center; gap: 12px; padding: 8px 0;
    border-bottom: 1px solid color-mix(in srgb, var(--u1-outline) 50%, transparent);
  }
  .hist:last-child { border-bottom: none; }
  .hist-thumb {
    width: 44px; height: 44px; flex-shrink: 0; border-radius: var(--u1-r-s);
    background: var(--u1-panel-highest); display: flex; align-items: center; justify-content: center; overflow: hidden;
  }
  .hist-thumb img { width: 100%; height: 100%; object-fit: contain; }
  .hist-thumb ha-icon { --mdc-icon-size: 22px; color: var(--u1-on-variant); }
  .hist-main { flex: 1; min-width: 0; }
  .hist-name { font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .hist-main .t-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .hist-side { display: flex; flex-direction: column; align-items: flex-end; gap: 4px; flex-shrink: 0; }
  .last-print { display: flex; gap: 12px; align-items: center; }
  .last-thumb { width: 64px; height: 64px; }
  .hist-cost { font-family: var(--u1-num); font-variant-numeric: tabular-nums; font-size: 13px; }

  /* ── Timelapses ──────────────────────────────────────────────────────── */
  .tl-thumb { position: relative; aspect-ratio: 16 / 9; height: auto; }
  /* 2.4.0b4: merged timelapse list – videos only on the printer are marked, greyed while it is off */
  button.file.tl { justify-content: flex-start; }
  .file.tl .tl-where { align-self: center; height: auto; min-height: 22px; max-width: 100%; gap: 4px; font-size: 11px;
    white-space: normal; line-height: 1.25; padding: 2px 8px; text-align: center; }
  .file.tl .tl-where ha-icon { --mdc-icon-size: 14px; }
  .file.tl[data-off] { opacity: .55; }
  .tl-thumb img { object-fit: cover; }
  .tl-play {
    position: absolute; inset: 0; margin: auto; --mdc-icon-size: 36px !important;
    color: #fff !important; filter: drop-shadow(0 1px 3px rgba(0,0,0,.6)); width: 36px; height: 36px;
  }
  dialog.u1video { max-width: min(960px, calc(100vw - 32px)); width: 100%; }
  .dlg.vid { gap: 10px; }
  .vid-box {
    background: #000; border-radius: var(--u1-r-m); overflow: hidden; min-height: 200px;
    display: flex; align-items: center; justify-content: center; color: #fff;
  }
  .vid-box video { width: 100%; max-height: 70vh; display: block; }
  a.btn {
    display: inline-flex; align-items: center; gap: 8px; height: 40px; padding: 0 16px;
    border-radius: var(--u1-r-full, 20px); border: 1px solid var(--u1-outline); color: var(--u1-on);
    text-decoration: none; font-weight: 500; font-size: 14px;
  }
  a.btn ha-icon { --mdc-icon-size: 18px; }
  @keyframes u1spin { to { transform: rotate(360deg); } }
  /* Print dialog: slicer settings */
  .dlg-settings { border: 1px solid var(--u1-outline); border-radius: var(--u1-r-m); padding: 0 12px; }
  .dlg-settings > summary { display: flex; align-items: center; gap: 8px; min-height: 40px; cursor: pointer;
    font-weight: 500; list-style: none; flex-wrap: wrap; }
  .dlg-settings > summary::-webkit-details-marker { display: none; }
  .dlg-settings > summary ha-icon { --mdc-icon-size: 18px; color: var(--u1-primary); }
  .dlg-settings > summary .t-label { font-weight: 400; }
  .dlg-settings[open] { padding-bottom: 10px; }
  .set-grid { display: grid; gap: 6px; }
  .set-row { display: grid; grid-template-columns: minmax(96px, auto) 1fr; gap: 12px; font-size: 13px; }
  .set-row .k { color: var(--u1-on-variant); }
  .set-row .v { min-width: 0; overflow-wrap: anywhere; }
  .set-temps { display: flex; flex-direction: column; gap: 4px; }
  .set-temp { display: inline-flex; align-items: center; gap: 6px; }
  .set-temp .spool-dot { width: 12px; height: 12px; }
  .spool-restore { display: flex; flex-direction: column; gap: 2px; width: 100%; }
  .spool-restore .spool-line { flex-direction: row; align-items: center; gap: 6px;
    border: 1px dashed var(--u1-primary); color: var(--u1-primary); font-weight: 500; line-height: 1.3; }
  .spool-restore .spool-line > span:last-child { min-width: 0; overflow-wrap: break-word; }
  .spool-restore .spool-dot { width: 12px; height: 12px; flex: none; }
  .spool-restore .spool-line .su1-spin { width: 12px; height: 12px; }
  .spool-other { all: unset; cursor: pointer; align-self: flex-start; padding: 2px 8px; font-size: 11px;
    color: var(--u1-on-variant); text-decoration: underline; text-underline-offset: 2px; }
  .spool-other:focus-visible { outline: 2px solid var(--u1-primary); border-radius: 6px; }
  /* Command sent, printer has not confirmed yet */
  .su1-spin {
    width: 16px; height: 16px; flex: none; border-radius: 50%;
    border: 2px solid currentColor; border-right-color: transparent;
    animation: u1spin .8s linear infinite;
  }
  button[aria-busy="true"] { cursor: progress; }
  button[aria-busy="true"]:disabled { opacity: .85; }
  button.pending { position: relative; cursor: progress; }
  button.pending::after {
    content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none;
    box-shadow: inset 0 0 0 2px var(--u1-primary); animation: pulse 1s ease-in-out infinite;
  }
  @container u1 (max-width: 520px) {
    .map-row { grid-template-columns: 1fr; }
    .map-slots { justify-content: flex-start; }
  }

  /* ── Messages ────────────────────────────────────────────────────────── */
  .alerts { display: flex; flex-direction: column; gap: 6px; }
  .alert {
    display: flex; gap: 10px; align-items: flex-start; padding: 10px 12px; border-radius: var(--u1-r-m);
    background: color-mix(in srgb, var(--u1-warn) 16%, transparent); color: var(--u1-on);
  }
  .alert[data-level="error"] { background: var(--u1-error-container); color: var(--u1-on-error-container); }
  .alert ha-icon { --mdc-icon-size: 20px; flex-shrink: 0; color: var(--u1-warn); }
  .alert > div { flex: 1; min-width: 0; }
  .alert > button { flex-shrink: 0; align-self: center; }
  .alert[data-level="error"] ha-icon { color: inherit; }
  .alert-text { font-weight: 500; }

  /* ── Queue, upload, reprint ──────────────────────────────────────────── */
  button.ghost { background: transparent; box-shadow: none; }
  button.ghost:hover { background: color-mix(in srgb, var(--u1-on) 8%, transparent); }
  .q-list { display: flex; flex-direction: column; gap: 6px; }
  .q-item {
    display: flex; align-items: center; gap: 10px; padding: 8px; border-radius: var(--u1-r-m);
    background: var(--u1-panel-high);
  }
  .q-item[data-first="1"] { box-shadow: inset 0 0 0 1px var(--u1-primary); }
  .q-pos { width: 22px; text-align: center; font-family: var(--u1-num); color: var(--u1-on-variant); flex-shrink: 0; }
  .q-meta { display: flex; gap: 8px; align-items: center; font-size: 12px; color: var(--u1-on-variant); margin-top: 2px; flex-wrap: wrap; }
  .q-meta ha-icon { --mdc-icon-size: 15px; }
  .q-meta .file-dots { margin: 0; }
  .q-sched { display: inline-flex; align-items: center; gap: 4px; }
  .q-sched[data-sched="confirm"], .q-sched[data-sched="missed"] { color: var(--u1-warn); font-weight: 500; }
  .q-sched[data-sched="error"] { color: var(--u1-error); }
  .q-btns { display: flex; gap: 4px; align-items: center; flex-shrink: 0; }
  .q-btns button.filled { height: 36px; padding: 0 14px; }
  .upl { display: flex; align-items: center; gap: 10px; font-size: 13px; }
  .upl ha-icon { --mdc-icon-size: 18px; color: var(--u1-primary); flex-shrink: 0; }
  .upl-name { max-width: 40%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .upl .track { flex: 1; }
  .hist-top { display: inline-flex; align-items: center; gap: 2px; }
  .hist-top button.icon { width: 32px; height: 32px; }
  label.pause-in { display: flex; align-items: center; gap: 8px; font-size: 14px; flex-wrap: wrap; }
  label.pause-in ha-icon { --mdc-icon-size: 18px; color: var(--u1-on-variant); }
  label.pause-in input {
    flex: 1; min-width: 120px; height: 36px; padding: 0 10px; border-radius: var(--u1-r-s);
    border: 1px solid var(--u1-outline); background: var(--u1-panel-high); color: var(--u1-on); font: inherit;
  }
  label.pause-in input:focus { outline: 2px solid var(--u1-primary); outline-offset: -1px; }
  /* 2.5.0b2: start-time picker (card/when.js) – chips, days, month calendar, clock face */
  .when { display: flex; flex-direction: column; gap: 8px; }
  .when-label { display: flex; align-items: center; gap: 8px; font-size: 14px; }
  .when-label ha-icon { --mdc-icon-size: 18px; color: var(--u1-on-variant); }
  .when .chip ha-icon { --mdc-icon-size: 16px; }
  .when-sum { display: flex; align-items: center; gap: 6px; padding: 4px 4px 4px 12px; border-radius: var(--u1-r-m);
    background: var(--u1-primary-container); color: var(--u1-on-primary-container); }
  .when-sum.past { background: var(--u1-error-container); color: var(--u1-on-error-container); }
  .when-sum ha-icon { --mdc-icon-size: 18px; }
  button.when-edit { flex: 1; text-align: left; background: none; border: none; color: inherit; font: inherit;
    font-weight: 500; padding: 6px 0; cursor: pointer; justify-content: flex-start; }
  .when-sum button.icon { color: inherit; }
  .when-pick { display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 10px;
    border-radius: var(--u1-r-m); background: var(--u1-panel-high); }
  .when-pick > .chips { justify-content: center; }
  .when-time { display: flex; align-items: center; gap: 2px; font-size: 36px; font-family: var(--u1-num); }
  button.when-hm { font: inherit; font-variant-numeric: tabular-nums; min-width: 72px; height: 56px; border-radius: var(--u1-r-s);
    border: none; background: var(--u1-panel-highest); color: var(--u1-on); cursor: pointer; }
  button.when-hm[aria-pressed="true"] { background: var(--u1-primary-container); color: var(--u1-on-primary-container); }
  svg.clock { width: min(240px, 100%); height: auto; touch-action: none; user-select: none; cursor: pointer; border-radius: 50%; }
  svg.clock:focus-visible { outline: 3px solid var(--u1-primary); outline-offset: 2px; }
  svg.clock .face { fill: var(--u1-panel-highest); }
  svg.clock .hand { stroke: var(--u1-primary); stroke-width: 2; }
  svg.clock .pin, svg.clock .knob { fill: var(--u1-primary); }
  svg.clock text { fill: var(--u1-on); font-size: 15px; text-anchor: middle; dominant-baseline: central; pointer-events: none;
    font-family: var(--u1-num); }
  svg.clock text.in { font-size: 12px; fill: var(--u1-on-variant); }
  svg.clock text.on { fill: var(--u1-on-primary); font-weight: 700; }
  .cal { width: min(280px, 100%); }
  .cal-head { display: flex; align-items: center; justify-content: space-between; font-weight: 500; }
  .cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 2px; text-align: center; }
  .cal-wd { font-size: 11px; color: var(--u1-on-variant); padding: 4px 0; }
  button.cal-day { height: 34px; border: none; border-radius: 50%; background: none; color: var(--u1-on); font: inherit;
    font-size: 13px; cursor: pointer; padding: 0; justify-content: center; }
  button.cal-day[data-today="1"] { box-shadow: inset 0 0 0 1px var(--u1-primary); }
  button.cal-day[aria-pressed="true"] { background: var(--u1-primary); color: var(--u1-on-primary); }
  button.cal-day[disabled] { opacity: .35; cursor: default; }
  .bed-ask { display: flex; flex-direction: column; gap: 6px; padding: 10px 12px; border-radius: var(--u1-r-m);
    background: color-mix(in srgb, var(--u1-warn) 12%, transparent); }

  /* ── Chart ───────────────────────────────────────────────────────────── */
  .chart-chips { margin-left: auto; display: flex; gap: 4px; flex-wrap: wrap; justify-content: flex-end; }
  .chart-chips .chip { height: 28px; padding: 0 10px; font-size: 12px; cursor: pointer; box-shadow: none; }
  .chart-chips .chip.sel { background: var(--u1-primary-container); color: var(--u1-on-primary-container); border-color: transparent; }
  .chart { display: flex; align-items: stretch; gap: 4px; height: 150px; padding-top: 6px; }
  .bar { flex: 1; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 4px; min-width: 0; }
  .bar-col { width: 100%; max-width: 34px; display: flex; flex-direction: column; justify-content: flex-end; min-height: 2px;
    border-radius: 4px 4px 0 0; overflow: hidden; background: var(--u1-panel-highest); }
  .bar-col i { display: block; width: 100%; }
  i.bar-ok { background: var(--u1-primary); }
  i.bar-fail { background: color-mix(in srgb, var(--u1-error) 70%, var(--u1-panel)); }
  .bar-x { font-size: 10px; color: var(--u1-on-variant); white-space: nowrap; overflow: hidden; max-width: 100%; }
  .legend { display: flex; align-items: center; gap: 6px; }
  .legend i { width: 10px; height: 10px; border-radius: 2px; display: inline-block; margin-left: 8px; }
  .legend i:first-child { margin-left: 0; }
  .top-file { margin-right: 10px; }

  /* ── Maintenance, archive ────────────────────────────────────────────── */
  .m-list { display: flex; flex-direction: column; gap: 10px; }
  .m-top { display: flex; align-items: center; flex-wrap: wrap; gap: 2px 8px; margin-bottom: 4px; }
  .m-name { flex: 1 1 0; min-width: 0; font-size: 14px; }
  .m-top .t-label { order: 3; flex: 1 1 100%; }
  .m-top button.icon { width: 32px; height: 32px; }
  /* 2.5.0b2: link to Snapmaker's maintenance guide, same size as the done button */
  a.m-guide { display: inline-flex; align-items: center; justify-content: center; width: 32px; height: 32px;
    margin-left: auto; border-radius: var(--u1-r-s); color: var(--u1-on-variant); }
  a.m-guide ha-icon { --mdc-icon-size: 18px; }
  a.m-guide:hover { background: color-mix(in srgb, var(--u1-on) 10%, transparent); color: var(--u1-primary); }
  a.m-guide:focus-visible { outline: 3px solid var(--u1-primary); outline-offset: 2px; }
  [data-guidelink] { color: var(--u1-primary); }
  .m-item[data-due="1"] .m-name { color: var(--u1-error); font-weight: 500; }
  .arch-head { display: flex; align-items: center; gap: 8px; margin-top: 14px; }
  .arch-head ha-icon { --mdc-icon-size: 18px; color: var(--u1-on-variant); }

  /* ── Settings: templates and paxx12 (2.4) ─────────────────────────────── */
  .cfg-tpl { width: 100%; justify-content: flex-start; text-align: left; gap: 12px; padding: 10px 12px; height: auto; margin-top: 8px; }
  .cfg-paxx-group { margin-top: 10px; text-transform: uppercase; letter-spacing: .06em; }

  /* ── Clock and own buttons (2.4, #16) ────────────────────────────────── */
  /* clock always on the far right, the state chips to its left */
  .head-clock { order: 10; margin-left: 4px; font-size: clamp(22px, 3.2cqw, 40px); font-weight: 400; line-height: 1;
    font-variant-numeric: tabular-nums; letter-spacing: .02em; color: var(--u1-on); white-space: nowrap; }
  @container u1 (max-width: 520px) { .head-clock { display: none; } }
  .ubtn { min-width: 0; }
  .ubtn .ubtn-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

  /* ── Message history (2.3) ───────────────────────────────────────────── */
  .elog { padding: 6px 0; border-bottom: 1px solid var(--u1-outline); }
  .elog > summary { display: flex; align-items: center; gap: 8px; cursor: pointer; min-height: 36px; list-style: none; }
  .elog > summary::-webkit-details-marker { display: none; }
  .elog .obj-count { margin-left: auto; }
  .elog[open] .caret { transform: rotate(180deg); }
  .elog-list { list-style: none; margin: 4px 0 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
  .elog-item { display: grid; grid-template-columns: auto 1fr; gap: 10px; align-items: baseline; font-size: 13px; }
  .elog-item[data-level="error"] .elog-text { color: var(--u1-error); }

  /* ── Moving by hand (2.3) ────────────────────────────────────────────── */
  .jog { display: flex; flex-direction: column; gap: 8px; padding-top: 6px; }
  .jog-steps { justify-content: flex-start; flex-wrap: nowrap; }
  .jog-row { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
  .jog-pad { display: grid; grid-template-columns: repeat(3, 44px); grid-template-rows: repeat(3, 44px); gap: 6px; }
  .jog-z { display: grid; grid-template-rows: 44px 44px 44px; gap: 6px; }
  .jog-btn { width: 44px; height: 44px; min-width: 44px; padding: 0; justify-content: center; }
  .jog-mid { display: flex; align-items: center; justify-content: center; font-size: 12px; color: var(--u1-on-variant); }

  /* ── Layer view ──────────────────────────────────────────────────────── */
  .lv { position: relative; aspect-ratio: 1 / 1; max-height: 360px; width: 100%; border-radius: var(--u1-r-m);
    /* Mid grey: black and white filaments stay visible in light and dark themes */
    background: color-mix(in srgb, #7a7d86 70%, var(--u1-panel)); overflow: hidden; display: flex; align-items: center; justify-content: center; }
  .lv svg { width: 100%; height: 100%; display: block; }
  .lv-bed { fill: none; stroke: rgba(255,255,255,.18); stroke-width: .3; stroke-dasharray: 2 2; }
  .lv-paths polyline { fill: none; stroke-linecap: round; stroke-linejoin: round; transition: opacity .4s; }
  .lv-paths polyline.todo { opacity: .28; }
  .lv-empty { fill: var(--u1-on-variant); font-size: 6px; text-anchor: middle; }
  .lv-msg { padding: 16px; text-align: center; }
  .lv-ctl { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto; gap: 6px 12px; align-items: end; }
  .lv-ctl[hidden] { display: none; }
  .lv-range { display: flex; flex-direction: column; gap: 2px; font-size: 11px; color: var(--u1-on-variant); min-width: 0; }
  .lv-range input { width: 100%; margin: 0; accent-color: var(--u1-primary); }
  .lv-ctl [data-lvlive][hidden] { display: none; }
  /* while dragging: no fade, the paths follow the slider directly */
  :is(.lv-panel, .pv):has([data-lvstep]:active) .lv-paths polyline { transition: none; }
  .pv { display: flex; flex-direction: column; gap: 8px; padding-top: 10px; }
  @media (max-width: 480px) { .lv-ctl { grid-template-columns: minmax(0, 1fr); } }
  .lv-legend { display: flex; gap: 6px 14px; flex-wrap: wrap; font-size: 12px; color: var(--u1-on-variant); }
  .lv-legend span { display: inline-flex; align-items: center; gap: 6px; }
  .lv-legend i { width: 10px; height: 10px; border-radius: 50%; display: inline-block; box-shadow: inset 0 0 0 1px rgba(127,127,127,.5); }
  .lv-legend i.lv-done { background: var(--u1-on); border-radius: 2px; }
  .lv-legend i.lv-todo { background: var(--u1-on); opacity: .2; border-radius: 2px; margin-left: 6px; }
  .lv-hint { margin-left: auto; }
  .lv-paths polyline.excl { opacity: .08; }
  .lv-mode { margin-left: 4px; }
  .lv-mode[aria-pressed="true"] { color: var(--u1-primary); }
  .lv[data-mode="bed"] { max-height: 420px; aspect-ratio: 290 / 338; margin: 0 auto; background: transparent; }
  .lv-frame { fill: color-mix(in srgb, var(--u1-on) 6%, var(--u1-panel-highest)); stroke: color-mix(in srgb, var(--u1-on) 18%, transparent); stroke-width: .8; }
  .lv-plate { fill: #26272c; stroke: color-mix(in srgb, var(--u1-on) 30%, transparent); stroke-width: .8; }
  .lv-grid { stroke: rgba(255,255,255,.05); stroke-width: .3; }
  .lv-grid.major { stroke: rgba(255,255,255,.12); stroke-width: .45; }
  .lv-origin { fill: var(--u1-primary); opacity: .7; }
  .lv-head rect:first-child { fill: color-mix(in srgb, var(--u1-on) 10%, var(--u1-panel-high)); stroke: color-mix(in srgb, var(--u1-on) 22%, transparent); stroke-width: .6; }
  .lv-head.act rect:first-child { stroke: var(--u1-primary); stroke-width: 1.2; }
  .lv-head.away rect:first-child { fill: transparent; stroke-dasharray: 3 2; }
  .lv-head.away .lv-band { opacity: .35; }
  .lv-head-n { fill: var(--u1-on-variant); font-size: 8px; text-anchor: middle; font-family: var(--u1-font); }
  .lv-gantry rect { fill: color-mix(in srgb, var(--u1-on) 14%, transparent); stroke: color-mix(in srgb, var(--u1-on) 28%, transparent); stroke-width: .5; }
  .lv-nozzle .carriage { fill: color-mix(in srgb, var(--u1-on) 18%, var(--u1-panel-high)); stroke: color-mix(in srgb, var(--u1-on) 40%, transparent); stroke-width: .6; }
  .lv-nozzle .ring { fill: color-mix(in srgb, var(--u1-primary) 22%, transparent); stroke: var(--u1-primary); stroke-width: .9; }
  .lv-nozzle .dot { fill: var(--u1-primary); }
  .lv-objs polygon { fill: transparent; stroke: var(--u1-on-variant); stroke-width: 1px; stroke-dasharray: 4 3; opacity: .6; }
  .lv-objs polygon.pick { cursor: pointer; pointer-events: all; }
  .lv-objs polygon.pick:hover { fill: color-mix(in srgb, var(--u1-error) 12%, transparent); stroke: var(--u1-error); opacity: 1; }
  .lv-objs polygon.cur { stroke: var(--u1-primary); stroke-dasharray: none; opacity: 1; }
  .lv-objs polygon.excl { fill: color-mix(in srgb, var(--u1-error) 14%, transparent); stroke: var(--u1-error); opacity: .8; }
  .lv-objects { display: flex; flex-direction: column; gap: 6px; }
  .lv-objects:empty { display: none; }
  .obj-box > summary { min-height: 36px; }
  .obj-box .obj-count { margin-left: auto; }
  .obj-box > .body { display: flex; flex-direction: column; gap: 6px; }
  .lv-objects .chip-row { display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-start; }
  /* 2.2.1 (#12): long names are cut, many objects scroll – the list never widens the card */
  .lv-panel, .lv-objects, .obj-box { min-width: 0; }
  .obj-box > .body { max-height: 240px; overflow-y: auto; overscroll-behavior: contain; }
  .obj-chip { cursor: pointer; max-width: 100%; min-width: 0; }
  .obj-chip .obj-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
  .obj-chip ha-icon { --mdc-icon-size: 16px; }
  .obj-chip.cur { border-color: var(--u1-primary); color: var(--u1-primary); }
  .obj-chip.off { text-decoration: line-through; opacity: .6; }

  /* ── Mini card ────────────────────────────────────────────────────────── */
  /* Mini card, 2.3.1: compact like Home Assistant's tile card */
  :host([mini]) ha-card { padding: 10px 12px; gap: 10px; }
  .mini-wrap { display: flex; flex-direction: column; gap: 10px; cursor: pointer; }
  .mini-tile { display: flex; align-items: center; gap: 10px; min-height: 36px; }
  .mini-icon {
    --tone: var(--u1-on-variant); --p: 0;
    position: relative; flex: none; width: 36px; height: 36px; padding: 0; border: 0; border-radius: 50%;
    display: grid; place-items: center; cursor: pointer; font: inherit;
    color: var(--tone); background: color-mix(in srgb, var(--tone) 18%, transparent);
    transition: color .3s, background-color .3s, transform .15s;
  }
  div.mini-icon { cursor: inherit; }
  .mini-icon ha-icon { --mdc-icon-size: 20px; }
  button.mini-icon:active:not([disabled]) { transform: scale(.9); }
  .mini-icon[disabled] { cursor: default; }
  .mini-icon[data-state="on"] { --tone: var(--u1-ok); }
  .mini-icon[data-state="printing"] { --tone: var(--u1-primary); }
  .mini-icon[data-state="paused"], .mini-icon[data-state="busy"] { --tone: var(--u1-warn); }
  .mini-icon[data-state="error"] { --tone: var(--u1-error); }
  /* progress as a thin ring around the icon */
  .mini-icon[data-state="printing"]::before, .mini-icon[data-state="paused"]::before {
    content: ""; position: absolute; inset: -3px; border-radius: 50%; pointer-events: none;
    background: conic-gradient(var(--tone) calc(var(--p) * 1%), color-mix(in srgb, var(--tone) 18%, transparent) 0);
    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 2.5px), #000 calc(100% - 2px));
    mask: radial-gradient(farthest-side, transparent calc(100% - 2.5px), #000 calc(100% - 2px));
    transition: background .6s;
  }
  .mini-icon[data-state="busy"] { animation: mini-pulse 1.6s ease-in-out infinite; }
  @keyframes mini-pulse { 50% { background: color-mix(in srgb, var(--tone) 38%, transparent); } }
  .mini-info { min-width: 0; flex: 1; }
  .mini-name { font-size: 14px; font-weight: 500; line-height: 20px; color: var(--u1-on); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .mini-sub { font-size: 12px; line-height: 16px; color: var(--u1-on-variant); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .mini-sub[data-tone="error"] { color: var(--u1-error); }
  .mini-sub[data-tone="warn"] { color: var(--u1-warn); }
  .mini-sub.swap { animation: mini-swap .35s ease-out; }
  @keyframes mini-swap { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
  .mini-bar { height: 3px; border-radius: 2px; overflow: hidden; background: color-mix(in srgb, var(--u1-on-variant) 22%, transparent); }
  .mini-bar i { display: block; height: 100%; background: var(--u1-primary); transition: width .6s; }
  .mini-bar[data-tone="warn"] i { background: var(--u1-warn); }
  .mini-bar[data-tone="error"] i { background: var(--u1-error); }
  @media (prefers-reduced-motion: reduce) {
    .mini-sub.swap, .mini-icon[data-state="busy"] { animation: none; }
  }
  .mini-fil { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; }
  .mini-slot { display: flex; flex-direction: column; align-items: center; gap: 2px; min-width: 0; text-align: center; }
  .mini-slot .spool { width: 32px; height: 32px; }
  .mini-slot[data-empty="1"] { opacity: .5; }
  .mini-mat { font-size: 11px; color: var(--u1-on-variant); max-width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .mini-g { font-size: 11px; }
  .mini-g[data-low="1"] { color: var(--u1-warn); }

  /* ── Tabs ──────────────────────────────────────────────────────────── */
  .tabs {
    display: flex; gap: 4px; overflow-x: auto; scrollbar-width: none;
    border-bottom: 1px solid var(--u1-outline); margin: 0 calc(-1 * var(--u1-pad)); padding: 0 var(--u1-pad);
  }
  .tabs::-webkit-scrollbar { display: none; }
  .tab {
    all: unset; cursor: pointer; flex-shrink: 0;
    display: inline-flex; align-items: center; gap: 6px;
    padding: 10px 12px; min-height: 24px;
    color: var(--u1-on-variant);
    font-size: var(--md-sys-typescale-title-small-size, 14px); font-weight: 500;
    border-bottom: 3px solid transparent; border-radius: 4px 4px 0 0;
    transition: color var(--u1-motion), border-color var(--u1-motion), background var(--u1-motion);
  }
  .tab ha-icon { --mdc-icon-size: 18px; }
  .tab:hover { background: color-mix(in srgb, var(--u1-on) 6%, transparent); }
  .tab:focus-visible { outline: 2px solid var(--u1-primary); outline-offset: -2px; }
  .tab[aria-selected="true"] { color: var(--u1-primary); border-bottom-color: var(--u1-primary); }
  @container u1 (max-width: 520px) { .tab span { display: none; } .tab { padding: 10px 14px; } .tab[aria-selected="true"] span { display: inline; } }
  .layout[hidden] { display: none; }

  /* ── Overlay on the camera image ─────────────────────────────────────── */
  .hud {
    position: absolute; left: 0; right: 0; bottom: 0; z-index: 2;
    padding: 28px 12px 0;
    background: linear-gradient(to top, rgba(0,0,0,.72), rgba(0,0,0,.35) 65%, transparent);
    color: #fff; pointer-events: none;
  }
  .hud-row { display: flex; align-items: center; gap: 6px 14px; flex-wrap: wrap; padding-bottom: 8px; font-size: 13px; }
  .hud-pct { display: inline-flex; align-items: baseline; gap: 2px; margin-right: 2px; }
  .hud-pct b { font-size: 22px; font-weight: 600; }
  .hud-pct small { font-size: 13px; opacity: .8; }
  .hud-item { display: inline-flex; align-items: center; gap: 4px; font-variant-numeric: tabular-nums; }
  .hud-item ha-icon { --mdc-icon-size: 16px; opacity: .8; }
  .hud-head { display: inline-flex; align-items: center; gap: 6px; margin-left: auto; opacity: .95; }
  .hud-head i { width: 12px; height: 12px; border-radius: 50%; border: 1px solid rgba(255,255,255,.6); }
  .hud-track { height: 4px; margin: 0 -12px; background: rgba(255,255,255,.2); }
  .hud-track i { display: block; height: 100%; background: var(--u1-primary); transition: width var(--u1-motion); }
  .thumb.top { top: 52px; bottom: auto; }
  /* 2.6.1 (#40): state pill and the planned pause in one row at the top left; the zoom
     buttons keep the right edge. Narrow cameras drop the layer, the pill never slides down. */
  .cam-top { position: absolute; left: 10px; top: 10px; right: 64px; z-index: 3;
    display: flex; align-items: flex-start; gap: 6px; min-width: 0; pointer-events: none; }
  .cam-top > * { min-width: 0; }
  /* 2.6 (#34): upcoming planned pause */
  .cam-pause {
    display: inline-flex; align-items: center; gap: 6px; flex: 0 1 auto; margin: 0 auto;
    padding: 6px 12px; border-radius: var(--u1-r-full); background: rgba(0,0,0,.6); color: #fff;
    backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
    font-size: 13px; line-height: 1.2; font-weight: 600; white-space: nowrap; overflow: hidden;
    font-variant-numeric: tabular-nums; }
  .cam-pause[hidden] { display: none; }
  .cam-pause .cp-text { overflow: hidden; text-overflow: ellipsis; }
  .cam-pause ha-icon { --mdc-icon-size: 16px; color: var(--u1-warn); flex-shrink: 0; }
  .stage .frame { container-type: inline-size; container-name: u1cam; }
  @container u1cam (max-width: 560px) {
    .cam-pause { margin: 0; padding: 6px 10px; font-size: 12px; }
    .cam-pause .cp-layer { display: none; }
  }
  .cam-state {
    position: relative; flex: 0 0 auto; max-width: 100%; /* 2.6.1: placed by .cam-top */
    display: inline-flex; align-items: center; gap: 8px; padding: 6px 12px 6px 10px;
    border-radius: var(--u1-r-full); background: rgba(0,0,0,.55); color: #fff;
    backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
    font-size: 13px; line-height: 1.2; pointer-events: none; }
  .cam-state .dot { width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; background: #9e9e9e; }
  .cam-state[data-tone="active"] .dot { background: var(--u1-primary); box-shadow: 0 0 0 0 var(--u1-primary); animation: u1pulse 1.8s ease-out infinite; }
  .cam-state[data-tone="ok"] .dot { background: var(--u1-ok); }
  .cam-state[data-tone="warn"] .dot { background: var(--u1-warn); }
  .cam-state[data-tone="error"] .dot { background: var(--u1-error); }
  .cam-state-text { display: flex; flex-direction: column; min-width: 0; }
  .cam-state-text b { font-weight: 600; }
  .cam-state-text small { font-size: 11px; opacity: .8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  @keyframes u1pulse { 0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--u1-primary) 70%, transparent); }
    100% { box-shadow: 0 0 0 8px transparent; } }
  @media (prefers-reduced-motion: reduce) { .cam-state .dot { animation: none !important; } }

  .no-cam-msg { display: flex; gap: 10px; align-items: center; color: var(--u1-on-variant); font-size: 13px; }
  .no-cam-msg ha-icon { --mdc-icon-size: 22px; flex-shrink: 0; }

  .danger-zone {
    display: flex; gap: 8px; align-items: center; flex-wrap: wrap;
    padding: 12px 14px; border-radius: var(--u1-r-l);
    border: 1px solid color-mix(in srgb, var(--u1-error) 40%, transparent);
    background: color-mix(in srgb, var(--u1-error) 8%, transparent);
  }
  .danger-zone .t-label { flex: 1; min-width: 140px; color: var(--u1-error); }

  .offline {
    display: flex; flex-direction: column; align-items: center; gap: 10px;
    padding: 48px 16px; color: var(--u1-on-variant); text-align: center;
  }
  .offline ha-icon { --mdc-icon-size: 48px; }
  /* 2.5: Switch on + Settings side by side, wrapping on narrow cards */
  .offline-acts { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
  .offline-acts ha-icon { --mdc-icon-size: 18px; }

  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { transition: none !important; animation: none !important; }
  }
`;
