// Copyright (c) 2026 JRS. GPL-3.0.
// Smart Dollhouse - custom web page for the ESPHome web server.
// web/build.py prepends `const DOCS = [...]` (the project docs) and writes web/dollhouse.js,
// which the firmware serves as /0.js. Talks to the device through ESPHome's REST API and the
// /events stream; nothing is loaded from the internet.

// ---- House layout: edit to match the rooms ------------------------------------------------
// Which light each window or door on the house drawing controls ("" = never lit).
// Lights not placed here are listed under "Other lights".
// Several openings may share one light.
const OPENINGS = {
  "Gable, left": "Zone 1", "Gable, right": "Zone 1", "Dormer": "Zone 2", "Porch": "Zone 3",
  "Front, left": "Zone 4", "Front, right": "Zone 5", "Front door": "Zone 6",
};
// Room names shown instead of the firmware's light names.
const LABELS = {
  "Zone 1": "Upper Bedroom 1", "Zone 2": "Upper Bedroom 2", "Zone 3": "Porch", "Zone 4": "Kitchen",
  "Zone 5": "Dining room", "Zone 6": "Living room", "Zone 7": "Bathroom",
};
// Colour lights, the prefix of their "<prefix> Red/Green/Blue[/White]" level numbers, and their
// channel count (4 = RGBW, 3 = RGB). Each board has only some of these; the others stay hidden.
const RGBW = {
  "AUX RGBW strip": ["AUX", 4], "RGB strip 1": ["RGB 1", 3], "RGB strip 2": ["RGB 2", 3],
  "Pixels 1": ["Pixels 1", 4], "Pixels 2": ["Pixels 2", 4], "Pixels 3": ["Pixels 3", 4], "Pixels 4": ["Pixels 4", 4],
};
const CHANNELS = [["Red", "#ff4d4d"], ["Green", "#3ddc84"], ["Blue", "#4d8dff"], ["White", "#fff4dc"]];
// --------------------------------------------------------------------------------------------

const ents = new Map();      // "light/Zone 1" -> latest state JSON
const views = new Map();     // "light/Zone 1" -> update function
const docs = typeof DOCS === "undefined" ? [] : DOCS;
let source;

const $ = (tag, cls, html) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html !== undefined) e.innerHTML = html;
  return e;
};
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const key = (domain, name) => `${domain}/${name}`;
const label = (name) => LABELS[name] || name;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

function post(domain, name, action, params = {}) {
  const qs = new URLSearchParams(params).toString();
  return fetch(`/${domain}/${encodeURIComponent(name)}/${action}${qs ? "?" + qs : ""}`, { method: "POST", body: "" })  // ESPHome needs Content-Length
    .catch(() => setStatus(false));
}

// Calls at most every `ms`, always delivering the last value.
function throttle(fn, ms) {
  let last = 0, timer = null, args;
  return (...a) => {
    args = a;
    const wait = last + ms - Date.now();
    if (wait <= 0) { last = Date.now(); fn(...args); }
    else if (!timer) timer = setTimeout(() => { timer = null; last = Date.now(); fn(...args); }, wait);
  };
}

// Vertical drag to set a level 0..1; a tap without movement calls onTap.
function dragLevel(el, get, onLevel, onTap, onEnd) {
  el.style.touchAction = "none";
  el.addEventListener("pointerdown", (e) => {
    const y0 = e.clientY, start = get();
    let moved = false, level = start;
    el.setPointerCapture(e.pointerId);
    const move = (ev) => {
      const dy = ev.clientY - y0;
      if (!moved && Math.abs(dy) < 6) return;
      moved = true;
      el.classList.add("dragging");
      level = clamp(start - dy / 140, 0, 1);
      onLevel(level);
    };
    const up = () => {
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerup", up);
      el.removeEventListener("pointercancel", up);
      el.classList.remove("dragging");
      if (moved) onEnd && onEnd(level); else onTap && onTap();
    };
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", up);
  });
}

const level = (s) => (s && s.state === "ON" ? (s.brightness ?? 255) / 255 : 0);

// ---- Rooms (monochromatic lights) -----------------------------------------------------------
// Ties an element to a dimmable light: tap toggles, vertical drag dims, --l and .on track it.
// A light can be bound to several elements (a room with two windows, a wall switch); they all follow it.
const lightShows = new Map();   // light name -> [show functions]
function onLight(name, fn) {
  if (!lightShows.has(name)) {
    lightShows.set(name, []);
    views.set(key("light", name), (s) => lightShows.get(name).forEach((f) => f(level(s), true)));
  }
  lightShows.get(name).push(fn);
}
function bindLight(el, name, onShow) {
  const k = key("light", name);
  const show = (l, fromDevice) => {
    if (fromDevice) el.classList.remove("missing");
    el.style.setProperty("--l", l.toFixed(3));
    el.classList.toggle("on", l > 0);
    onShow(l);
  };
  onLight(name, show);
  const showAll = (l) => lightShows.get(name).forEach((f) => f(l));
  const send = throttle((l) => l > 0.005
    ? post("light", name, "turn_on", { brightness: Math.round(l * 255), transition: 0.15 })
    : post("light", name, "turn_off"), 150);
  dragLevel(el, () => level(ents.get(k)), (l) => { showAll(l); send(l); },
    () => post("light", name, "toggle"));
  el.classList.add("missing");
}
const pctText = (l) => (l > 0 ? Math.round(l * 100) + "%" : "off");

// A small pendant lamp, for lights that have no window on the drawing.
function roomView(name, cls = "room") {
  const el = $("div", cls);
  el.innerHTML = `<div class="window"><div class="glow"></div><div class="panes"></div><div class="pct"></div></div>
    <div class="label">${esc(label(name))}</div>`;
  const pct = el.querySelector(".pct");
  bindLight(el, name, (l) => { pct.textContent = pctText(l); });
  return el;
}

// ---- The house drawing ------------------------------------------------------------------------
// Drawn after the real house: front gable with two windows, dormer, porch roof with four globe lights, two ground-floor
// windows, front door with oval glass, porch deck on a brick foundation, and the duck on the chimney.
const SVGNS = "http://www.w3.org/2000/svg";
// Openings on the drawing: x, y, width, height of the glass, and the kind.
const SHAPES = {
  "Gable, left": [257, 232, 96, 196, "sash"],
  "Gable, right": [384, 232, 90, 196, "sash"],
  "Dormer": [672, 240, 88, 180, "sash"],
  "Front, left": [245, 598, 93, 222, "sash"],
  "Front, right": [403, 598, 90, 222, "sash"],
  "Front door": [660, 606, 88, 236, "door"],   // runs down to the porch deck (y 842)
  "Porch": [0, 0, 0, 0, "porch"],
};
const HOUSE_ART = `
<defs>
  <pattern id="clap" width="12" height="11" patternUnits="userSpaceOnUse">
    <rect width="12" height="11" fill="#dcd8cf"/><rect y="9" width="12" height="2" fill="#b9b3a5"/></pattern>
  <pattern id="batten" width="15" height="10" patternUnits="userSpaceOnUse">
    <rect width="15" height="10" fill="#e6e3dc"/><rect x="11" width="4" height="10" fill="#c2bcaf"/></pattern>
  <pattern id="shingle" width="24" height="18" patternUnits="userSpaceOnUse">
    <rect width="24" height="18" fill="#94603e"/>
    <path d="M0 8.5H24M0 17.5H24" stroke="#5f3922" stroke-width="1.8"/>
    <path d="M8 0V8.5M20 9V18" stroke="#5f3922" stroke-width="1.3"/>
    <path d="M1 3h5M13 12h6" stroke="#ad7650" stroke-width="1.4"/></pattern>
  <pattern id="wood" width="140" height="24" patternUnits="userSpaceOnUse">
    <rect width="140" height="24" fill="#a8733f"/>
    <path d="M0 7q35-5 70 0t70 0M0 17q35 4 70 0t70 0" fill="none" stroke="#8f5f31" stroke-width="1.5"/></pattern>
  <pattern id="brick" width="32" height="16" patternUnits="userSpaceOnUse">
    <rect width="32" height="16" fill="#b9b0a2"/>
    <rect x="1" y="1" width="30" height="6.5" fill="#94432c"/><rect x="-15" y="9" width="30" height="6" fill="#8a3d28"/>
    <rect x="17" y="9" width="30" height="6" fill="#a04b31"/>
    <path d="M3 3h9M21 12h7" stroke="#b5603f" stroke-width="1.2"/></pattern>
  <radialGradient id="lit" cx="50%" cy="35%" r="75%">
    <stop offset="0" stop-color="#fff3d6"/><stop offset=".45" stop-color="#ffc56b"/><stop offset="1" stop-color="#ff9b3d"/></radialGradient>
  <filter id="spill" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="18"/></filter>
  <filter id="moonglow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="10"/></filter>
</defs>
<circle cx="70" cy="40" r="30" fill="#f4ecd2" opacity=".35" filter="url(#moonglow)"/>
<circle cx="70" cy="40" r="24" fill="#f4ecd2"/><circle cx="80" cy="34" r="22" fill="#18223a"/>
<ellipse cx="490" cy="995" rx="470" ry="16" fill="#0006"/>
<rect x="105" y="286" width="775" height="264" fill="url(#clap)"/>
<rect x="124" y="520" width="756" height="376" fill="url(#clap)"/>
<!-- Main roof, front gable and dormer all end on one eave line (y 290) -->
<polygon points="130,100 837,100 918,290 62,290" fill="url(#shingle)"/>
<path d="M130 100H837" stroke="#5f3922" stroke-width="5"/>
<path d="M62 290H918" stroke="#7a4c2e" stroke-width="7"/>
<g>
  <rect x="833" y="22" width="48" height="190" fill="#a06a3f"/>
  <path d="M843 22V212M857 22V212M871 22V212" stroke="#87552f" stroke-width="2"/>
  <rect x="824" y="12" width="66" height="16" fill="#b37a48"/>
  <ellipse cx="855" cy="0" rx="17" ry="10" fill="#ffd23f"/>
  <circle cx="866" cy="-14" r="8" fill="#ffd23f"/>
  <path d="M873 -15l9 2-9 3z" fill="#ff8a1f"/><circle cx="868" cy="-16" r="1.6" fill="#222"/>
  <path d="M844 -2q6-7 13 0" fill="none" stroke="#e6b81f" stroke-width="2"/>
</g>
<!-- dormer: same pitch as the front gable, eaves part-way up the main roof (y 227); its window runs
     down through the roof to the wall below, with a thin strip of siding each side -->
<rect x="655" y="225" width="122" height="75" fill="url(#clap)"/>
<polygon points="645,227 716,160 787,227" fill="#e3dfd6"/>
<!-- dormer gingerbread, meeting the trim -->
<polygon points="671,205 716,163 761,205" fill="#6f7886" opacity=".75"/>
<path d="M716 205L702 176M716 205L730 176M716 205L691 186M716 205L741 186M716 205L680 197M716 205L752 197" stroke="#a8a496" stroke-width="1.6"/>
<path d="M671 205q11.2 10.1 22.5 0q11.2 10.1 22.5 0q11.2 10.1 22.5 0q11.2 10.1 22.5 0" fill="none" stroke="#a8a496" stroke-width="2.4"/>
<path d="M671 205H761" stroke="#a8a496" stroke-width="3.2"/>
<path d="M716 163V213" stroke="#a8a496" stroke-width="3.2"/><circle cx="716" cy="215" r="2.8" fill="#a8a496"/>
<polyline points="639,227 716,155 793,227" fill="none" stroke="#b4b0a6" stroke-width="18"/>
<polygon points="177,475 177,242 366,66 555,242 555,475" fill="url(#batten)"/>
<!-- gable gingerbread, meeting the fascia -->
<polygon points="298,128 366,64 434,128" fill="#6f7886" opacity=".75"/>
<path d="M366 128L346 83M366 128L386 83M366 128L329 99M366 128L403 99M366 128L312 115M366 128L420 115" stroke="#a8a496" stroke-width="2.0"/>
<path d="M298 128q17.0 15.3 34.0 0q17.0 15.3 34.0 0q17.0 15.3 34.0 0q17.0 15.3 34.0 0" fill="none" stroke="#a8a496" stroke-width="3.0"/>
<path d="M298 128H434" stroke="#a8a496" stroke-width="4.0"/>
<path d="M366 64V138" stroke="#a8a496" stroke-width="4.0"/><circle cx="366" cy="141" r="3.5" fill="#a8a496"/>
<polyline points="110,290 366,52 622,290" fill="none" stroke="#b4b0a6" stroke-width="18"/>
<rect x="192" y="528" width="354" height="314" fill="url(#batten)"/>
<!-- Porch roof: asymmetrical Dutch hip. The left hip runs in one slope down from the front gable's
     left edge to the eave. On the right, from the dormer window's bottom-left corner, the hip line runs down to the
     front corner and the roof's top edge slopes down along the wall to the right corner (siding shows above it);
     between them is the 45-degree facet over the stairs. -->
<polygon points="177,441 668,437 820,512 20,514" fill="url(#shingle)"/>
<polygon points="668,437 880,500 820,512" fill="url(#shingle)"/>
<polygon points="668,437 880,500 820,512" fill="#00000026"/>
<path d="M668 437L820 512" stroke="#5f3922" stroke-width="3"/>
<polygon points="20,514 820,512 820,532 20,534" fill="#8c5a33"/>
<polygon points="820,512 880,500 880,520 820,532" fill="#7a4c2c"/>
<path d="M645 600L704 566L763 600Z" fill="#a8a496"/>
<rect x="642" y="598" width="124" height="8" fill="#a8a496"/>
<rect x="100" y="842" width="748" height="54" fill="url(#wood)"/>
<rect x="100" y="896" width="780" height="88" fill="url(#brick)"/>
<path d="M100 896H880" stroke="#6f4622" stroke-width="3"/>
<g id="openings"></g>`;

function openingArt(x, y, w, h, kind) {
  const t = 9, trim = "#a8a496";
  const spill = `<rect class="spill" x="${x - 20}" y="${y - 20}" width="${w + 40}" height="${h + 40}" rx="20"
    fill="#ffb54d" filter="url(#spill)"/>`;
  const pct = `<text class="pct" x="${x + w / 2}" y="${y + h / 2 + 9}">off</text>`;
  if (kind === "porch") {   // four globe lights under the porch roof (cad: 20 mm globe); light falls on the deck
    return `<ellipse class="spill" cx="474" cy="866" rx="380" ry="42" fill="#ffb54d" filter="url(#spill)"/>
      <rect class="spill" x="40" y="532" width="820" height="26" fill="#ffb54d" filter="url(#spill)"/>
      <rect x="100" y="842" width="748" height="54" fill="transparent"/>
      <circle class="spill" cx="130" cy="562" r="34" fill="#ffb54d" filter="url(#spill)"/>
      <rect x="125" y="534" width="10" height="12" fill="#3b3a36"/><rect x="122" y="544" width="16" height="5" rx="2" fill="#3b3a36"/>
      <circle cx="130" cy="562" r="14" fill="#2a3045"/><circle class="glow" cx="130" cy="562" r="14" fill="url(#lit)"/>
      <circle cx="125" cy="557" r="3.5" fill="#fff" opacity=".35"/>
      <circle class="spill" cx="340" cy="562" r="34" fill="#ffb54d" filter="url(#spill)"/>
      <rect x="335" y="534" width="10" height="12" fill="#3b3a36"/><rect x="332" y="544" width="16" height="5" rx="2" fill="#3b3a36"/>
      <circle cx="340" cy="562" r="14" fill="#2a3045"/><circle class="glow" cx="340" cy="562" r="14" fill="url(#lit)"/>
      <circle cx="335" cy="557" r="3.5" fill="#fff" opacity=".35"/>
      <circle class="spill" cx="550" cy="562" r="34" fill="#ffb54d" filter="url(#spill)"/>
      <rect x="545" y="534" width="10" height="12" fill="#3b3a36"/><rect x="542" y="544" width="16" height="5" rx="2" fill="#3b3a36"/>
      <circle cx="550" cy="562" r="14" fill="#2a3045"/><circle class="glow" cx="550" cy="562" r="14" fill="url(#lit)"/>
      <circle cx="545" cy="557" r="3.5" fill="#fff" opacity=".35"/>
      <circle class="spill" cx="760" cy="562" r="34" fill="#ffb54d" filter="url(#spill)"/>
      <rect x="755" y="534" width="10" height="12" fill="#3b3a36"/><rect x="752" y="544" width="16" height="5" rx="2" fill="#3b3a36"/>
      <circle cx="760" cy="562" r="14" fill="#2a3045"/><circle class="glow" cx="760" cy="562" r="14" fill="url(#lit)"/>
      <circle cx="755" cy="557" r="3.5" fill="#fff" opacity=".35"/>
      <text class="pct" x="474" y="880">off</text>`;
  }
  if (kind === "door") {
    const cx = x + w / 2, cy = y + h * 0.42, rx = w * 0.22, ry = h * 0.28;
    return `${spill}<rect x="${x - t}" y="${y - 2}" width="${w + 2 * t}" height="${h + 2}" fill="${trim}"/>
      <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#b9b4a7"/>
      <rect x="${x + 8}" y="${y + h - 52}" width="${w - 16}" height="40" fill="none" stroke="#9c978a" stroke-width="2"/>
      <ellipse cx="${cx}" cy="${cy}" rx="${rx + 5}" ry="${ry + 5}" fill="#9c978a"/>
      <ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="#1d2740"/>
      <ellipse class="glow" cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="url(#lit)"/>
      <circle cx="${x + w - 13}" cy="${y + h * 0.6}" r="4" fill="#d9c27a"/>
      <text class="pct" x="${cx}" y="${y + h - 24}">off</text>`;
  }
  return `${spill}<rect x="${x - t}" y="${y - t}" width="${w + 2 * t}" height="${h + 2 * t}" fill="${trim}"/>
    <rect x="${x - 15}" y="${y + h + 5}" width="${w + 30}" height="9" fill="${trim}"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#1d2740"/>
    <path d="M${x} ${y + h * 0.7}L${x + w * 0.7} ${y}H${x + w * 0.95}L${x} ${y + h * 0.97}Z" fill="#fff" opacity=".05"/>
    <rect class="glow" x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#lit)"/>
    <rect x="${x}" y="${y + h / 2 - 4}" width="${w}" height="8" fill="${trim}"/>
    <rect x="${x + w / 2 - 1.5}" y="${y}" width="3" height="${h}" fill="${trim}" opacity=".8"/>
    ${pct}`;
}

function houseView(placed) {
  const wrap = $("div", "scene");
  const svg = document.createElementNS(SVGNS, "svg");
  svg.setAttribute("viewBox", "0 -30 960 1040");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "The dollhouse. Tap a window to switch its room on or off.");
  svg.innerHTML = HOUSE_ART;
  const layer = svg.querySelector("#openings");
  const hint = "Tap a window, the door or the porch to switch that light on or off. Drag up or down to dim.";
  const cap = $("p", "caption hint", hint);
  let active = null;
  for (const [spot, [x, y, w, h, kind]] of Object.entries(SHAPES)) {
    const g = document.createElementNS(SVGNS, "g");
    g.setAttribute("class", "opening");
    g.innerHTML = openingArt(x, y, w, h, kind);
    layer.append(g);
    const name = OPENINGS[spot];
    if (!name) { g.classList.add("unused"); continue; }
    placed.add(name);
    const title = document.createElementNS(SVGNS, "title");
    title.textContent = label(name);
    g.prepend(title);
    const pcts = g.querySelectorAll(".pct");
    let now = 0;
    const caption = () => { cap.textContent = `${label(name)} · ${pctText(now)}`; };
    bindLight(g, name, (l) => {
      now = l;
      pcts.forEach((p) => { p.textContent = pctText(l); });
      if (active === g) caption();
    });
    g.addEventListener("pointerenter", () => { active = g; caption(); });
    g.addEventListener("pointerleave", () => { if (active === g && !g.classList.contains("dragging")) { active = null; cap.textContent = hint; } });
  }
  wrap.append(svg, cap);
  return wrap;
}

// ---- RGBW lights with per-channel faders ------------------------------------------------------
function rgbwView(name, prefix, nch) {
  const k = key("light", name);
  const el = $("section", "card rgbw missing absent");
  el.innerHTML = `<header><div class="swatch"></div><h3>${esc(label(name))}</h3>
    <button class="power" aria-label="On/off"></button></header><div class="faders"></div>
    <div class="effects"></div>`;
  const swatch = el.querySelector(".swatch");
  const vals = [0, 0, 0, 0];
  const paint = () => {
    const [r, g, b, w] = vals.map((v) => v / 100);
    const c = (x) => Math.round(255 * Math.min(1, x + w * 0.85));
    swatch.style.background = `rgb(${c(r)},${c(g)},${c(b)})`;
    swatch.style.boxShadow = `0 0 ${8 + 30 * Math.max(r, g, b, w)}px rgb(${c(r)},${c(g)},${c(b)})`;
    swatch.style.opacity = Math.max(r, g, b, w) > 0 ? 1 : 0.25;
  };
  const faders = el.querySelector(".faders");
  CHANNELS.slice(0, nch).forEach(([ch, color], i) => {
    const num = `${prefix} ${ch}`;
    const f = $("div", "fader");
    f.style.setProperty("--c", color);
    f.innerHTML = `<div class="track"><div class="fill"></div></div><div class="val">0</div><div class="ch">${ch[0]}</div>`;
    const set = (v) => {
      vals[i] = v;
      f.style.setProperty("--v", (v / 100).toFixed(3));
      f.querySelector(".val").textContent = Math.round(v);
      paint();
    };
    const send = throttle((v) => post("number", num, "set", { value: Math.round(v) }), 150);
    dragLevel(f, () => vals[i] / 100, (l) => { set(l * 100); send(l * 100); },
      () => { const v = vals[i] > 0 ? 0 : 100; set(v); send(v); });
    views.set(key("number", num), (s) => set(Number(s.value ?? s.state) || 0));
    faders.append(f);
  });
  el.querySelector(".power").onclick = () => post("light", name, "toggle");
  const fx = el.querySelector(".effects");
  views.set(k, (s) => {
    el.classList.remove("missing", "absent");
    el.classList.toggle("on", s.state === "ON");
    if (Array.isArray(s.effects) && s.effects.length > 1 && !fx.childElementCount) {
      s.effects.forEach((e) => {
        const b = $("button", "chip", esc(e));
        b.onclick = () => post("light", name, "turn_on", { effect: e });
        fx.append(b);
      });
    }
    fx.querySelectorAll(".chip").forEach((b) => b.classList.toggle("sel", b.textContent === (s.effect || "None")));
  });
  return el;
}

// ---- Wall switches --------------------------------------------------------------------------
// Each plate works like the real switch: tap toggles its zone; double tap fades to 100 % (or off
// from 100 %); hold dims up or down while held, opposite to the last hold (up from off, down from
// full). The plate glows while its room is on; the paddle lights while the real switch is pressed.
const HOLD_MS = 500, DOUBLE_MS = 350, RAMP_MS = 100, RAMP_STEP = 0.04, RAMP_MIN = 0.02;
const rampDir = {};   // zone -> +1 / -1, the last hold direction
function switchView(name) {
  const n = name.replace("Switch ", ""), zone = `Zone ${n}`;
  const wrap = $("div", "switch");
  const el = $("button", "plate missing", `<div class="paddle"></div><span>${esc(n)}</span>`);
  el.title = `${label(zone)}: tap to switch, double-tap for full or off, hold to dim`;
  wrap.append(el, $("div", "swlabel", esc(label(zone))));
  const now = () => level(ents.get(key("light", zone)));
  let holdTimer = null, ramp = null, single = null, lvl = 0;
  const stopRamp = () => { clearInterval(ramp); ramp = null; };
  const startHold = () => {
    holdTimer = null;
    lvl = now();
    const dir = lvl <= RAMP_MIN ? 1 : lvl >= 0.99 ? -1 : -(rampDir[zone] || 1);
    rampDir[zone] = dir;
    ramp = setInterval(() => {
      lvl = clamp(lvl + dir * RAMP_STEP, RAMP_MIN, 1);
      post("light", zone, "turn_on", { brightness: Math.round(lvl * 255), transition: 0.1 });
    }, RAMP_MS);
  };
  el.addEventListener("pointerdown", () => {
    el.classList.add("pressing");
    holdTimer = setTimeout(startHold, HOLD_MS);
  });
  el.addEventListener("pointerup", () => {
    el.classList.remove("pressing");
    if (ramp) { stopRamp(); return; }           // end of a hold
    if (!holdTimer) return;
    clearTimeout(holdTimer); holdTimer = null;
    if (single) {                                // second tap: double
      clearTimeout(single); single = null;
      if (now() >= 0.99) post("light", zone, "turn_off", { transition: 1 });
      else post("light", zone, "turn_on", { brightness: 255, transition: 1 });
    } else {
      single = setTimeout(() => { single = null; post("light", zone, "toggle"); }, DOUBLE_MS);
    }
  });
  const cancel = () => { el.classList.remove("pressing"); clearTimeout(holdTimer); holdTimer = null; stopRamp(); };
  el.addEventListener("pointercancel", cancel);
  el.addEventListener("pointerleave", cancel);
  el.addEventListener("click", (e) => { if (e.detail === 0) post("light", zone, "toggle"); });   // keyboard
  el.addEventListener("contextmenu", (e) => e.preventDefault());   // long-press menu on phones
  views.set(key("binary_sensor", name), (s) => {
    el.classList.remove("missing");
    el.classList.toggle("pressed", s.value === true || s.state === "ON");
  });
  onLight(zone, (l) => el.classList.toggle("lit", l > 0));
  return wrap;
}

// ---- Markdown (enough for the project docs) -------------------------------------------------
function inline(s) {
  return esc(s)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/~~([^~]+)~~/g, "<del>$1</del>")
    .replace(/(^|[\s(])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>")
    .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/(^|\s)(https?:\/\/[^\s<]+)/g, '$1<a href="$2" target="_blank" rel="noopener">$2</a>');
}
function markdown(md) {
  const out = [], lines = md.replace(/\r/g, "").split("\n");
  for (let i = 0; i < lines.length;) {
    const l = lines[i];
    if (/^```/.test(l)) {
      const buf = [];
      for (i++; i < lines.length && !/^```/.test(lines[i]); i++) buf.push(lines[i]);
      out.push(`<pre>${esc(buf.join("\n"))}</pre>`); i++;
    } else if (/^#{1,6} /.test(l)) {
      const n = l.match(/^#+/)[0].length;
      out.push(`<h${n}>${inline(l.slice(n + 1))}</h${n}>`); i++;
    } else if (/^---+\s*$/.test(l)) { out.push("<hr>"); i++; }
    else if (/^\|/.test(l)) {
      const rows = [];
      for (; i < lines.length && /^\|/.test(lines[i]); i++) rows.push(lines[i]);
      const cells = (r) => r.replace(/^\||\|\s*$/g, "").split("|").map((c) => inline(c.trim()));
      const body = rows.filter((r, j) => !(j === 1 && /^[\s|:-]+$/.test(r)));
      out.push("<div class=tbl><table><thead><tr>" + cells(body[0]).map((c) => `<th>${c}</th>`).join("") +
        "</tr></thead><tbody>" + body.slice(1).map((r) => "<tr>" + cells(r).map((c) => `<td>${c}</td>`).join("") + "</tr>").join("") +
        "</tbody></table></div>");
    } else if (/^\s*([-*]|\d+\.) /.test(l)) {
      const ordered = /^\s*\d+\./.test(l), items = [];
      for (; i < lines.length && /^\s*([-*]|\d+\.) /.test(lines[i]); i++)
        items.push(`<li${/^\s{2,}/.test(lines[i]) ? " class=sub" : ""}>${inline(lines[i].replace(/^\s*([-*]|\d+\.) /, ""))}</li>`);
      out.push(ordered ? `<ol>${items.join("")}</ol>` : `<ul>${items.join("")}</ul>`);
    } else if (!l.trim()) i++;
    else {
      const buf = [];
      for (; i < lines.length && lines[i].trim() && !/^(#|\||```|---|\s*([-*]|\d+\.) )/.test(lines[i]); i++) buf.push(lines[i]);
      out.push(`<p>${inline(buf.join(" "))}</p>`);
    }
  }
  return out.join("\n");
}

// ---- Page -----------------------------------------------------------------------------------
let statusEl;
function setStatus(ok) {
  statusEl.className = "status " + (ok ? "ok" : "bad");
  statusEl.textContent = ok ? "Connected" : "Reconnecting…";
}

function build() {
  document.querySelector("esp-app")?.remove();
  document.title = "Dollhouse";
  const meta = $("meta"); meta.name = "viewport"; meta.content = "width=device-width,initial-scale=1";
  document.head.append(meta);

  const app = $("div", "app");
  const top = $("header", "top");
  top.innerHTML = `<h1>Dollhouse</h1><span class="status">Connecting…</span>`;
  statusEl = top.querySelector(".status");
  const off = $("button", "alloff", "Lights out");
  off.onclick = () => post("button", "All off", "press");
  top.append(off);

  const tabs = $("nav", "tabs");
  const pages = {};
  const show = (id) => {
    Object.entries(pages).forEach(([k, p]) => p.hidden = k !== id);
    tabs.querySelectorAll("button").forEach((b) => b.classList.toggle("sel", b.dataset.id === id));
    location.hash = id;
  };
  [["house", "House"], ["accents", "Accents"], ["docs", "Docs"]].forEach(([id, name]) => {
    const b = $("button", "", name); b.dataset.id = id; b.onclick = () => show(id); tabs.append(b);
  });

  // House
  const house = $("main", "page house");
  const placed = new Set();
  house.append(houseView(placed));
  const lamps = $("div", "lamps");
  house.append($("h2", "", "Other lights"), lamps);
  const plates = $("div", "plates");
  for (let n = 1; n <= 8; n++) plates.append(switchView(`Switch ${n}`));
  house.append($("h2", "", "Wall switches"), plates,
    $("p", "hint", "Like the real switches: tap to turn a room on or off, double-tap for full brightness (or off from full), hold to dim up or down. Each hold goes the opposite way to the last."));

  // Accents
  const acc = $("main", "page accents");
  Object.entries(RGBW).forEach(([n, [p, nch]]) => { placed.add(n); acc.append(rgbwView(n, p, nch)); });
  acc.append($("p", "hint", "Drag a channel up or down to set its level; tap it to switch that channel fully on or off."));

  // Docs
  const doc = $("main", "page docs");
  if (docs.length) {
    const list = $("div", "doclist"), body = $("article", "doc");
    docs.forEach((d, i) => {
      const b = $("button", "chip", esc(d.title));
      b.onclick = () => {
        body.innerHTML = markdown(d.md);
        list.querySelectorAll(".chip").forEach((c) => c.classList.toggle("sel", c === b));
      };
      list.append(b);
      if (i === 0) b.click();
    });
    doc.append(list, body);
  } else doc.append($("p", "hint", "No documents were built into this firmware."));

  pages.house = house; pages.accents = acc; pages.docs = doc;
  const foot = $("footer", "foot");
  const classic = $("button", "linkish", "Standard ESPHome page (needs internet)");
  classic.onclick = () => {
    source && source.close();
    document.body.innerHTML = "<esp-app></esp-app>";
    const s = document.createElement("script");
    s.src = "https://oi.esphome.io/v3/www.js";
    document.body.append(s);
  };
  foot.append(classic);
  app.append(top, tabs, house, acc, doc, foot);
  document.body.append(app);
  show(["house", "accents", "docs"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "house");

  // Any light that isn't a room or RGBW light shows as a lamp.
  views.set("*light", (s, name) => {
    if (placed.has(name)) return;
    placed.add(name);
    lamps.append(roomView(name, "room lamp"));
  });
}

function connect() {
  source = new EventSource("/events");
  source.onopen = () => setStatus(true);
  source.onerror = () => setStatus(false);
  source.addEventListener("ping", (e) => {
    setStatus(true);
    try {
      const c = JSON.parse(e.data);
      if (c.title) { document.querySelector(".top h1").textContent = c.title; document.title = c.title; }
    } catch (_) { /* keep-alive pings carry no JSON */ }
  });
  source.addEventListener("state", (e) => {
    let s;
    try { s = JSON.parse(e.data); } catch (_) { return; }
    if (!s.id) return;
    const slash = s.id.indexOf("/");
    const domain = s.id.slice(0, slash);
    const name = s.name || s.id.slice(s.id.lastIndexOf("/") + 1);
    const k = key(domain, name);
    ents.set(k, s);
    if (domain === "light") views.get("*light")(s, name);   // adds a lamp if it isn't on the drawing
    if (views.has(k)) views.get(k)(s);
  });
}

build();
connect();
