/* app.js — wires every UI control to Flask API */

const api = async (route, data) => {
  const r = await fetch(route, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data)
  });
  await loadState(true);
  return r;
};


let _lastKey = null;
const _img = new Image();
function _paint(tint) {
  const canvas = document.getElementById("moonCanvas");
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  ctx.globalCompositeOperation = "source-over";
  ctx.drawImage(_img, 0, 0, W, H);
  ctx.globalCompositeOperation = "multiply";
  ctx.fillStyle = `rgb(${tint.join(",")})`;
  ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = "destination-in";
  ctx.drawImage(_img, 0, 0, W, H);
  ctx.globalCompositeOperation = "source-over";
}
function drawMoon(phaseKey, tint) {
  const sig = phaseKey + "|" + tint.join(",");
  if (sig === _lastKey) return;
  _lastKey = sig;
  if (_img.complete && _img.src.endsWith(`/${phaseKey}.png`)) { _paint(tint); return; }
  _img.onload = () => _paint(tint);
  _img.src = `/static/phases/${phaseKey}.png`;
}

// ── Load state from API ─────────────────────────────────────────────────────
async function loadState(force) {
  if (force !== true && document.activeElement && document.activeElement.type === "range") return;
  try {
    const [stateRes, zodiacRes] = await Promise.all([
      fetch("/api/status"),
      fetch("/api/zodiac")
    ]);
    if (!stateRes.ok || !zodiacRes.ok) throw new Error("API error " + stateRes.status + "/" + zodiacRes.status);
    const d = await stateRes.json();
    const z = await zodiacRes.json();

    // Controls
    syncSwitch("powerSwitch", d.on);
    syncSwitch("cornerSwitch", d.corner_sign);
    syncSwitch("astrologySwitch", d.show_astrology);
    document.getElementById("brightnessSlider").value = d.brightness;
    document.getElementById("bVal").textContent       = d.brightness + "%";
    document.getElementById("nightStart").value       = d.night_start || "22:30";
    document.getElementById("dayStart").value         = d.day_start   || "07:00";
    document.getElementById("nightBrightness").value  = d.night_brightness;
    document.getElementById("nbVal").textContent      = d.night_brightness + "%";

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
      drawMoon(d.phase.phase_key, d.tint);
    }

    // Preview reflects real display state
    const eff = d.effective_brightness;
    const mc = document.getElementById("moonCanvas");
    mc.style.filter  = `brightness(${eff / 100})`;
    mc.style.opacity = eff > 0 ? 1 : 0;
    document.getElementById("cornerSymbol").style.display = d.corner_sign ? "grid" : "none";
    const modes = { moon_sign: "Moon + sign", moon_only: "Moon only", moon_time: "Moon + time" };
    document.getElementById("displayModeLabel").textContent = modes[d.display_mode] || "";
    document.getElementById("scheduleLabel").textContent =
      `Night dim at ${d.night_start} · ${d.night_brightness}%`;

    // Astrology cards
    if (z.moon_phase) {
      document.getElementById("moonMeaningTitle").textContent = (z.moon_phase.label || "") + " — " + (z.moon_phase.tone || "");
      document.getElementById("moonMeaningShort").textContent = z.moon_phase.meaning_short || "";
      document.getElementById("moonMeaningLong").textContent  = z.moon_phase.meaning_long  || "";
    }
    if (z.zodiac) {
      document.getElementById("signChip").textContent     = z.zodiac.symbol + " " + z.zodiac.label;
      document.getElementById("zodiacTitle").textContent  = z.zodiac.label + " · " + z.zodiac.element;
      document.getElementById("zodiacShort").textContent  = z.zodiac.meaning_short || "";
      document.getElementById("zodiacLong").textContent   = z.zodiac.meaning_long  || "";
      document.getElementById("cornerSymbol").textContent = z.zodiac.symbol;
    }

    // Show/hide astrology section
    const aSection = document.getElementById("astrologySection");
    if (aSection) aSection.style.display = d.show_astrology ? "block" : "none";

    document.getElementById("statusText").textContent =
      "Connected · " + (d.phase ? d.phase.phase_name : "");
  } catch (e) {
    console.error("loadState failed:", e);
    const s = document.getElementById("statusText");
    if (s) s.textContent = "Connection problem";
  }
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
    night_start:      document.getElementById("nightStart").value,
    day_start:        document.getElementById("dayStart").value,
    night_brightness: parseInt(document.getElementById("nightBrightness").value),
  });
  btn.textContent = "Saved ✓";
  btn.classList.add("saved");
  setTimeout(() => { btn.textContent = "Save schedule"; btn.classList.remove("saved"); }, 2000);
}

async function setPalette(palette) {
  document.querySelectorAll("[data-palette]").forEach(b => b.classList.remove("active"));
  document.querySelector(`[data-palette="${palette}"]`).classList.add("active");
  await api("/api/palette", { palette });
}

async function setDisplayMode(mode) {
  document.querySelectorAll("[data-mode]").forEach(b => b.classList.remove("active"));
  document.querySelector(`[data-mode="${mode}"]`).classList.add("active");
  await api("/api/display-mode", { mode });
}

async function setCornerSign(enabled) { await api("/api/corner-sign", { enabled }); }

async function setAstrology(enabled) { await api("/api/astrology", { enabled }); }

async function setTransition(style) { await api("/api/transition", { style }); }

// ── Init ─────────────────────────────────────────────────────────────────
loadState(true);
setInterval(() => loadState(false), 60000);