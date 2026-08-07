/* Chart.js setup: two rolling real-time line charts (gas + environment).
   Exposes window.LSCharts.push(reading) and .seed(historyArray). */
(function () {
  "use strict";

  const WINDOW = (window.LEAKSENSE && window.LEAKSENSE.chartWindow) || 300; // seconds
  const MAX_POINTS = WINDOW; // 1 Hz -> one point per second

  Chart.defaults.color = "#838ba1";
  Chart.defaults.borderColor = "rgba(255,255,255,.06)";
  Chart.defaults.font.family = "Inter, Segoe UI, system-ui, sans-serif";

  // Neon glow: soften a shadow under each line stroke for the aurora look.
  const glow = {
    id: "neonGlow",
    beforeDatasetsDraw(chart) {
      const ctx = chart.ctx;
      ctx.save();
      ctx.shadowBlur = 14;
    },
    afterDatasetDraw(chart, args) {
      const ds = chart.data.datasets[args.index];
      chart.ctx.shadowColor = ds.borderColor;
    },
    afterDatasetsDraw(chart) { chart.ctx.restore(); },
  };
  Chart.register(glow);

  const baseOptions = {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { intersect: false, mode: "index" },
    plugins: {
      legend: { labels: { usePointStyle: true, boxWidth: 8, padding: 16, color: "#c2c8d6", font: { weight: "600" } } },
      tooltip: {
        backgroundColor: "rgba(12,14,22,.92)", padding: 12, cornerRadius: 10,
        titleColor: "#fff", bodyColor: "#c2c8d6", borderColor: "rgba(255,255,255,.12)", borderWidth: 1,
      },
    },
    scales: {
      x: { ticks: { maxTicksLimit: 8, maxRotation: 0 }, grid: { display: false } },
      y: { beginAtZero: true, grid: { color: "rgba(255,255,255,.06)" }, border: { display: false } },
    },
  };

  function line(label, color) {
    return {
      label,
      data: [],
      borderColor: color,
      backgroundColor: (c) => {
        const { ctx, chartArea } = c.chart;
        if (!chartArea) return color + "22";
        const g = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
        g.addColorStop(0, color + "55");
        g.addColorStop(1, color + "00");
        return g;
      },
      borderWidth: 2.5,
      pointRadius: 0,
      tension: 0.35,
      fill: true,
    };
  }

  const gasChart = new Chart(document.getElementById("gasChart"), {
    type: "line",
    data: {
      labels: [],
      datasets: [
        line("MQ2", "#ff3b3b"),
        line("MQ5", "#ffd24a"),
        line("MQ135", "#a5e26b"),
      ],
    },
    options: baseOptions,
  });

  const envChart = new Chart(document.getElementById("envChart"), {
    type: "line",
    data: {
      labels: [],
      datasets: [
        line("Temperature (°C)", "#ff5a5a"),
        line("Humidity (%)", "#5aa9ff"),
      ],
    },
    options: baseOptions,
  });

  function trim(chart) {
    if (chart.data.labels.length > MAX_POINTS) {
      chart.data.labels.shift();
      chart.data.datasets.forEach((d) => d.data.shift());
    }
  }

  function push(r) {
    const label = new Date(r.timestamp).toLocaleTimeString();
    gasChart.data.labels.push(label);
    gasChart.data.datasets[0].data.push(r.mq2);
    gasChart.data.datasets[1].data.push(r.mq5);
    gasChart.data.datasets[2].data.push(r.mq135);
    trim(gasChart);
    gasChart.update("none");

    envChart.data.labels.push(label);
    envChart.data.datasets[0].data.push(r.temperature);
    envChart.data.datasets[1].data.push(r.humidity);
    trim(envChart);
    envChart.update("none");
  }

  function seed(history) {
    (history || []).forEach((r) => {
      const label = new Date(r.timestamp).toLocaleTimeString();
      gasChart.data.labels.push(label);
      gasChart.data.datasets[0].data.push(r.mq2);
      gasChart.data.datasets[1].data.push(r.mq5);
      gasChart.data.datasets[2].data.push(r.mq135);
      envChart.data.labels.push(label);
      envChart.data.datasets[0].data.push(r.temperature);
      envChart.data.datasets[1].data.push(r.humidity);
    });
    trim(gasChart); trim(envChart);
    gasChart.update("none"); envChart.update("none");
  }

  window.LSCharts = { push, seed };
})();
