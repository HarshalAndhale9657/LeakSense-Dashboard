/* Logs page: paginated sensor packet table with search + CSV export. */
(function () {
  "use strict";
  const { getJSON, fmtTime, escapeHtml } = window.LS;
  const body = document.getElementById("logsBody");
  const searchEl = document.getElementById("logSearch");
  const limitEl = document.getElementById("logLimit");
  const exportBtn = document.getElementById("exportCsv");

  function boolPill(v, onCls) {
    return v
      ? '<span class="pill ' + onCls + '">YES</span>'
      : '<span class="pill pill-muted">no</span>';
  }

  function rowHtml(r) {
    return "<tr>" +
      "<td>" + r.id + "</td>" +
      "<td>" + fmtTime(r.timestamp) + "</td>" +
      "<td>" + r.mq2 + "</td><td>" + r.mq5 + "</td><td>" + r.mq135 + "</td>" +
      "<td>" + r.temperature + "</td><td>" + r.humidity + "</td>" +
      "<td>" + boolPill(r.flame, "pill-danger") + "</td>" +
      "<td>" + boolPill(r.relay, "pill-ok") + "</td>" +
      "<td>" + boolPill(r.fan, "pill-ok") + "</td>" +
      "<td>" + boolPill(r.buzzer, "pill-danger") + "</td>" +
      "<td>" + boolPill(r.gasDetected, "pill-danger") + "</td>" +
      "<td>" + escapeHtml(r.gsm) + "</td>" +
      "</tr>";
  }

  async function load() {
    const limit = limitEl.value;
    const search = searchEl.value.trim();
    const q = "/api/logs?limit=" + encodeURIComponent(limit) +
      (search ? "&search=" + encodeURIComponent(search) : "");
    exportBtn.href = "/api/logs.csv?limit=" + encodeURIComponent(limit);
    try {
      const rows = await getJSON(q);
      body.innerHTML = rows.length
        ? rows.map(rowHtml).join("")
        : '<tr><td colspan="13" class="text-center text-muted py-4">No records</td></tr>';
    } catch (e) {
      body.innerHTML =
        '<tr><td colspan="13" class="text-center text-danger py-4">Failed to load logs</td></tr>';
    }
  }

  let debounce;
  searchEl.addEventListener("input", () => {
    clearTimeout(debounce);
    debounce = setTimeout(load, 300);
  });
  limitEl.addEventListener("change", load);
  document.getElementById("refreshLogs").addEventListener("click", load);
  load();
})();
