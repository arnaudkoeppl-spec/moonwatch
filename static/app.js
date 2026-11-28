/* app.js — wires every UI control to Flask API */

const api = (route, data) => fetch(route, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data)
});

// ── Moon canvas renderer (matches Python terminator logic) ─────────────────
function drawMoon(illum, angle, palette) {
  const palettes = {
    warm_ivory:  { lit:[210,200,170], dark:[12,10,22] },
    soft_amber:  { lit:[239,180,100], dark:[18,10,5]  },
    cool_silver: { lit:[210,220,235], dark:[10,12,20] },
    rose_dusk:   { lit:[230,185,185], dark:[18,10,14] },
  };
  const pal    = palettes[palette] || palettes.warm_ivory;
  const canvas = document.getElementById("moonCanvas");
  const ctx    = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const cx = W/2, cy = H/2, r = W/2 - 4;

  ctx.clearRect(0, 0, W, H);
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI*2);
  ctx.fillStyle = "#0d0d1a";
  ctx.fill();
  ctx.clip();

  const imgData  = ctx.createImageData(W, H);
  const termCos  = Math.cos(angle * Math.PI / 180);
  const waxing   = angle < 0;

  for (let py = 0; py < H; py++) {
    for (let px = 0; px < W; px++) {
      const dx = px - cx, dy = py - cy;
      const dist = Math.sqrt(dx*dx + dy*dy);
      if (dist > r) continue;
      const nx = dx/r, ny = dy/r;
      const latScale = Math.sqrt(Math.max(0, 1 - ny*ny));
      const termXLat = termCos * latScale;
      let lit;
      if (illum > 0.98)      lit = true;
      else if (illum < 0.02) lit = false;
      else if (waxing)       lit = nx > -termXLat;
      else                   lit = nx <  termXLat;
      const t = Math.min(1, (r - dist) / 6);
      const c = lit ? pal.lit : pal.dark;
      const i = (py * W + px) * 4;
      imgData.data[i]   = Math.round(c[0] * t + c[0]*0.8*(1-t));
      imgData.data[i+1] = Math.round(c[1] * t + c[1]*0.8*(1-t));
      imgData.data[i+2] = Math.round(c[2] * t + c[2]*0.8*(1-t));
      imgData.data[i+3] = 255;
    }
  }
  ctx.putImageData(imgData, 0, 0);
  ctx.restore();
}

// ── Load state from API ─────────────────────────────────────────────────────
async function loadState() {
  const [stateRes, zodiacRes] = await Promise.all([
    fetch("/api/status"),
    fetch("/api/zodiac")
  ]);
  const d = await stateRes.json();
  const z = await zodiacRes.json();

  // Controls
  document.getElementById("powerToggle").checked      = d.on;
  document.getElementById("brightnessSlider").value   = d.brightness;
  document.getElementById("bVal").textContent         = d.brightness + "%";
  document.getElementById("nightStart").value         = d.night_start || "22:30";
  document.getElementById("dayStart").value           = d.day_start   || "07:00";
  document.getElementById("nightBrightness").value    = d.night_brightness || 20;
  document.getElementById("nbVal").textContent        = (d.night_brightness || 20) + "%";
  document.getElementById("cornerToggle").checked     = d.corner_sign;
  document.getElementById("astrologyToggle").checked  = d.show_astrology;

  // Palette
  document.querySelectorAll("[data-palette]").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.palette === d.palette);
  });

  // Display mode
  document.querySelectorAll("[data-mode]").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.mode === d.display_mode);
  });

  // Transition
  const tSel = document.getElementById("transitionSelect");
  if (tSel) tSel.value = d.transition || "fade";

  // Phase
  if (d.phase) {
    document.getElementById("phaseName").textContent  = d.phase.phase_name || "—";
    document.getElementById("phaseIllum").textContent =
      (d.phase.illumination * 100).toFixed(1) + "% illuminated · " +
      d.phase.age_days.toFixed(1) + " days";
    drawMoon(d.phase.illumination, d.phase.phase_angle, d.palette);
  }

  // Astrology cards
  if (z.moon_phase) {
    document.getElementById("moonMeaningTitle").textContent  = (z.moon_phase.label || "") + " — " + (z.moon_phase.tone || "");
    document.getElementById("moonMeaningShort").textContent  = z.moon_phase.meaning_short || "";
    document.getElementById("moonMeaningLong").textContent   = z.moon_phase.meaning_long  || "";
  }
  if (z.zodiac) {
    document.getElementById("signChip").textContent         = z.zodiac.symbol + " " + z.zodiac.label;
    document.getElementById("zodiacTitle").textContent      = z.zodiac.label + " · " + z.zodiac.element;
    document.getElementById("zodiacShort").textContent      = z.zodiac.meaning_short || "";
    document.getElementById("zodiacLong").textContent       = z.zodiac.meaning_long  || "";
    document.getElementById("cornerSymbol").textContent     = z.zodiac.symbol;
  }

  // Show/hide astrology section
  const aSection = document.getElementById("astrologySection");
  if (aSection) aSection.style.display = d.show_astrology ? "block" : "none";
}

// ── Control handlers ────────────────────────────────────────────────────────
async function setPower(on) { await api("/api/power", { on }); }

async function setBrightness(val) {
  document.getElementById("bVal").textContent = val + "%";
  await api("/api/brightness", { value: parseInt(val) });
}

async function saveSchedule() {
  const btn = document.getElementById("saveBtn");
  await api("/api/schedule", {
    night_start:       document.getElementById("nightStart").value,
    day_start:         document.getElementById("dayStart").value,
    night_brightness:  parseInt(document.getElementById("nightBrightness").value),
  });
  btn.textContent = "Saved ✓";
  btn.classList.add("saved");
  setTimeout(() => { btn.textContent = "Save schedule"; btn.classList.remove("saved"); }, 2000);
}

async function setPalette(palette) {
  document.querySelectorAll("[data-palette]").forEach(b => b.classList.remove("active"));
  document.querySelector(`[data-palette="${palette}"]`).classList.add("active");
  await api("/api/palette", { palette });
  const stateRes = await fetch("/api/status");
  const d = await stateRes.json();
  if (d.phase) drawMoon(d.phase.illumination, d.phase.phase_angle, palette);
}

async function setDisplayMode(mode) {
  document.querySelectorAll("[data-mode]").forEach(b => b.classList.remove("active"));
  document.querySelector(`[data-mode="${mode}"]`).classList.add("active");
  await api("/api/display-mode", { mode });
}

async function setCornerSign(enabled) { await api("/api/corner-sign", { enabled }); }

async function setAstrology(enabled) {
  const cfg = await (await fetch("/api/status")).json();
  cfg.show_astrology = enabled;
  // persist via a simple brightness call structure — or direct
  const aSection = document.getElementById("astrologySection");
  if (aSection) aSection.style.display = enabled ? "block" : "none";
}

async function setTransition(style) { await api("/api/transition", { style }); }

// ── Init ─────────────────────────────────────────────────────────────────
loadState();
setInterval(loadState, 60000);
