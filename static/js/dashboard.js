/* Dashboard page controller: hero status, gas gauges, env cards, chips,
   charts and recent alerts — all driven by live Socket.IO updates. */
(function () {
  "use strict";
  const { socket, fmtTime, escapeHtml, getJSON } = window.LS;

  const ADC_MAX = 4095;
  const GAS = ["mq2", "mq5", "mq135"];
  const recentAlerts = [];
  // Sensible defaults; refreshed from /api/system.
  let thresholds = { mq2: 600, mq5: 600, mq135: 700, temperature: 50 };

  const $ = (id) => document.getElementById(id);
  const setText = (id, v) => { const e = $(id); if (e) e.textContent = v; };

  // ---- Gauges ---------------------------------------------------------------
  const GREEN = "#a5e26b", YELLOW = "#ffd24a", RED = "#ff3b3b";
  function updateGauge(key, value) {
    const gauge = $("gauge-" + key);
    const tag = $("gt-" + key);
    if (!gauge) return;
    const pct = Math.max(0, Math.min(100, (value / ADC_MAX) * 100));
    const limit = thresholds[key] || ADC_MAX;
    const ratio = value / limit;

    let color = GREEN, cls = "", icon = "check-circle-fill", label = "Normal";
    if (ratio >= 1) { color = RED; cls = "danger"; icon = "exclamation-octagon-fill"; label = "Danger"; }
    else if (ratio >= 0.75) { color = YELLOW; cls = "warn"; icon = "exclamation-triangle-fill"; label = "Elevated"; }

    gauge.style.setProperty("--pct", pct.toFixed(1));
    gauge.style.setProperty("--gcolor", color);
    setText("gv-" + key, value);
    if (tag) {
      tag.className = "gauge-tag " + cls;
      tag.innerHTML = '<i class="bi bi-' + icon + '"></i> ' + label;
    }
  }

  // ---- Chips ----------------------------------------------------------------
  function setChip(cardId, valueId, text, cls) {
    const card = $(cardId), val = $(valueId);
    if (val) val.textContent = text;
    if (card) { card.className = "chip" + (cls ? " " + cls : ""); }
  }

  // ---- Hero -----------------------------------------------------------------
  function updateHero(r) {
    const hero = $("hero"), badge = $("heroBadge");
    const leak = r.gasDetected || r.flame;
    if (leak) {
      hero.className = "hero leak";
      badge.innerHTML = '<i class="bi bi-exclamation-octagon-fill"></i>';
      setText("heroStatus", "LEAK DETECTED");
      $("heroSub").textContent = r.flame
        ? "Flame detected — mitigation active"
        : "Gas concentration above safe threshold";
    } else {
      hero.className = "hero";
      badge.innerHTML = '<i class="bi bi-shield-check"></i>';
      setText("heroStatus", "SAFE");
      $("heroSub").textContent = "All sensors within normal range";
    }
    setText("hm-temp", r.temperature);
    setText("hm-hum", r.humidity);
    setText("hm-gsm", r.gsm || "—");
  }

  // ---- Full render ----------------------------------------------------------
  function render(r) {
    if (!r || r.timestamp === undefined) return;
    updateHero(r);
    GAS.forEach((k) => updateGauge(k, r[k]));
    setText("m-temperature", r.temperature);
    setText("m-humidity", r.humidity);

    setChip("s-flame", "v-flame", r.flame ? "Detected" : "Not Detected", r.flame ? "danger" : "");
    setChip("s-relay", "v-relay", r.relay ? "ON" : "OFF", r.relay ? "on" : "");
    setChip("s-fan", "v-fan", r.fan ? "ON" : "OFF", r.fan ? "on" : "");
    setChip("s-buzzer", "v-buzzer", r.buzzer ? "ON" : "OFF", r.buzzer ? "danger" : "");
    setChip("s-gsm", "v-gsm", r.gsm || "—", "info");
  }

  // ---- Recent alerts --------------------------------------------------------
  function renderRecentAlerts() {
    const body = $("recentAlerts");
    if (!body) return;
    if (recentAlerts.length === 0) {
      body.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">No alerts yet — all clear</td></tr>';
      return;
    }
    body.innerHTML = recentAlerts.slice(0, 6).map((a) =>
      "<tr>" +
      "<td>" + fmtTime(a.timestamp) + "</td>" +
      '<td><span class="pill pill-danger">' + escapeHtml(a.type) + "</span></td>" +
      "<td>" + escapeHtml(a.sensor) + "</td>" +
      "<td>" + (a.value == null ? "—" : a.value) + "</td>" +
      "<td>" + escapeHtml(a.message) + "</td>" +
      "</tr>"
    ).join("");
  }

  // ---- Live events ----------------------------------------------------------
  socket.on("sensor_update", (r) => { render(r); if (window.LSCharts) window.LSCharts.push(r); });
  socket.on("alert", (a) => { recentAlerts.unshift(a); renderRecentAlerts(); });

  // ---- Initial load ---------------------------------------------------------
  (async function init() {
    try {
      const [sys, latest, history, alerts] = await Promise.all([
        getJSON("/api/system").catch(() => null),
        getJSON("/api/latest"),
        getJSON("/api/history"),
        getJSON("/api/alerts?limit=6"),
      ]);
      if (sys && sys.thresholds) thresholds = sys.thresholds;
      if (window.LSCharts) window.LSCharts.seed(history);
      if (latest && latest.timestamp) render(latest);
      alerts.forEach((a) => recentAlerts.push(a));
      renderRecentAlerts();
    } catch (e) {
      console.error("Dashboard init failed", e);
    }
  })();
})();
