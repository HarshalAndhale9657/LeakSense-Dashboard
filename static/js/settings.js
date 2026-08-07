/* Settings page: live system info + threshold updates. */
(function () {
  "use strict";
  const { getJSON, fmtTime } = window.LS;

  async function loadSystem() {
    try {
      const s = await getJSON("/api/system");
      set("sysConn", s.connected ? (s.simulated ? "Simulated · Live" : "Connected") : "Offline");
      set("sysPackets", s.packets_received);
      set("sysInvalid", s.invalid_packets);
      set("sysRecords", s.total_records);
      set("sysLast", fmtTime(s.last_packet_at));
    } catch (e) { /* ignore */ }
  }
  function set(id, v) {
    const el = document.getElementById(id);
    if (el) el.textContent = v == null ? "—" : v;
  }

  const form = document.getElementById("thresholdForm");
  const status = document.getElementById("saveStatus");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    const payload = {};
    fd.forEach((v, k) => (payload[k] = parseFloat(v)));
    status.textContent = "Saving…";
    status.style.color = "var(--muted)";
    try {
      const r = await fetch("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!r.ok) throw new Error();
      status.textContent = "✓ Applied";
      status.style.color = "var(--ok)";
    } catch (e) {
      status.textContent = "✗ Failed";
      status.style.color = "var(--danger)";
    }
    setTimeout(() => (status.textContent = ""), 3000);
  });

  loadSystem();
  setInterval(loadSystem, 3000);
})();
