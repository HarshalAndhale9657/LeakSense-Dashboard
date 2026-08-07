/* Shared helpers: Socket.IO connection, clock, connection pill, toasts.
   Every page includes this; it exposes window.LS for the page scripts. */
(function () {
  "use strict";

  const socket = io({ transports: ["websocket", "polling"] });

  // ---- Clock --------------------------------------------------------------
  const clockEl = document.getElementById("clock");
  function tick() {
    if (clockEl) clockEl.textContent = new Date().toLocaleTimeString();
  }
  setInterval(tick, 1000);
  tick();

  // ---- Connection pill / offline banner -----------------------------------
  const pill = document.getElementById("connPill");
  const pillText = document.getElementById("connText");
  const simBadge = document.getElementById("simBadge");
  const offlineBanner = document.getElementById("offlineBanner");

  function setConnection(state) {
    if (!pill) return;
    pill.classList.remove("online", "offline");
    if (state.connected) {
      pill.classList.add("online");
      pillText.textContent = state.simulated ? "Simulated · Live" : "ESP32 · Live";
      if (offlineBanner) offlineBanner.classList.add("d-none");
    } else {
      pill.classList.add("offline");
      pillText.textContent = "ESP32 Offline";
      if (offlineBanner) offlineBanner.classList.remove("d-none");
    }
    if (simBadge) simBadge.classList.toggle("d-none", !state.simulated);
  }

  socket.on("status", setConnection);
  socket.on("connect", () => { if (pillText) pillText.textContent = "Connecting…"; });
  socket.on("disconnect", () => setConnection({ connected: false, simulated: false }));

  // ---- Toast notifications for alerts --------------------------------------
  const toastRoot = document.getElementById("toastRoot");
  function showToast(alert) {
    if (!toastRoot) return;
    const el = document.createElement("div");
    el.className = "toast leak-toast align-items-center show";
    el.setAttribute("role", "alert");
    el.innerHTML =
      '<div class="d-flex"><div class="toast-body">' +
      '<i class="bi bi-exclamation-octagon-fill ti"></i>' +
      "<span>" + escapeHtml(alert.message) + "</span>" +
      '</div><button type="button" class="btn-close me-2 m-auto" ' +
      'data-bs-dismiss="toast"></button></div>';
    toastRoot.appendChild(el);
    setTimeout(() => el.remove(), 8000);
  }
  socket.on("alert", showToast);

  // ---- Utilities ----------------------------------------------------------
  function escapeHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  function fmtTime(iso) {
    if (!iso) return "—";
    const d = new Date(iso);
    return isNaN(d) ? iso : d.toLocaleString();
  }
  async function getJSON(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error("HTTP " + r.status);
    return r.json();
  }

  window.LS = { socket, showToast, escapeHtml, fmtTime, getJSON, setConnection };
})();
