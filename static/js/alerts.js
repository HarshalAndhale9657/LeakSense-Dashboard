/* Alert History page: full table, live-appends new alerts. */
(function () {
  "use strict";
  const { socket, getJSON, fmtTime, escapeHtml } = window.LS;
  const body = document.getElementById("alertsBody");

  function rowHtml(a) {
    return "<tr>" +
      "<td>" + fmtTime(a.timestamp) + "</td>" +
      '<td><span class="pill pill-danger">' + escapeHtml(a.type) + "</span></td>" +
      "<td>" + escapeHtml(a.sensor) + "</td>" +
      "<td>" + (a.value == null ? "—" : a.value) + "</td>" +
      "<td>" + escapeHtml(a.message) + "</td>" +
      "<td>" + escapeHtml(a.action || "—") + "</td>" +
      "</tr>";
  }

  async function load() {
    try {
      const alerts = await getJSON("/api/alerts?limit=200");
      body.innerHTML = alerts.length
        ? alerts.map(rowHtml).join("")
        : '<tr><td colspan="6" class="text-center text-muted py-4">No alerts recorded</td></tr>';
    } catch (e) {
      body.innerHTML =
        '<tr><td colspan="6" class="text-center text-danger py-4">Failed to load alerts</td></tr>';
    }
  }

  socket.on("alert", (a) => {
    if (body.querySelector(".text-muted, .text-danger")) body.innerHTML = "";
    body.insertAdjacentHTML("afterbegin", rowHtml(a));
  });

  document.getElementById("refreshAlerts").addEventListener("click", load);
  load();
})();
