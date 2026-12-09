const CHART_PALETTE = {
  teal: "#0b5e55",
  tealSoft: "rgba(11, 94, 85, 0.14)",
  cobalt: "#2f6fa3",
  cobaltSoft: "rgba(47, 111, 163, 0.14)",
  plum: "#5b4fa0",
  plumSoft: "rgba(91, 79, 160, 0.14)",
  amber: "#c9772b",
  amberSoft: "rgba(201, 119, 43, 0.14)",
  crimson: "#a93114",
  crimsonSoft: "rgba(169, 49, 20, 0.12)",
  slate: "#55635e",
  grid: "#e6e9e2",
  text: "#55635e",
  dark: "#0e1f1c",
};

const BASE_TOOLTIP = {
  backgroundColor: "#0e1f1c",
  titleColor: "#ffffff",
  bodyColor: "#eaf2ef",
  padding: 10,
  cornerRadius: 8,
  titleFont: { family: "'Inter', sans-serif", size: 12, weight: "600" },
  bodyFont: { family: "'IBM Plex Mono', monospace", size: 12 },
};

function renderStressTrendChart(canvasId, timeline) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !Array.isArray(timeline) || timeline.length === 0 || typeof Chart === "undefined") {
    return null;
  }

  return new Chart(canvas, {
    type: "line",
    data: {
      labels: timeline.map((pt) => pt.label),
      datasets: [
        {
          label: "Stress (0-42)",
          data: timeline.map((pt) => pt.stress_score),
          borderColor: CHART_PALETTE.teal,
          backgroundColor: CHART_PALETTE.tealSoft,
          fill: true,
          borderWidth: 2.4,
          tension: 0.28,
          pointRadius: 4,
          pointBackgroundColor: "#ffffff",
          pointBorderWidth: 2,
        },
        {
          label: "Anxiety (0-42)",
          data: timeline.map((pt) => pt.anxiety_score),
          borderColor: CHART_PALETTE.crimson,
          backgroundColor: "transparent",
          borderWidth: 2,
          tension: 0.28,
          pointRadius: 3.5,
        },
        {
          label: "Depression (0-42)",
          data: timeline.map((pt) => pt.depression_score),
          borderColor: CHART_PALETTE.cobalt,
          backgroundColor: "transparent",
          borderWidth: 2,
          borderDash: [5, 4],
          tension: 0.28,
          pointRadius: 3.5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        tooltip: BASE_TOOLTIP,
        legend: {
          position: "bottom",
          labels: {
            boxWidth: 12,
            usePointStyle: true,
            color: CHART_PALETTE.dark,
            font: { family: "'IBM Plex Sans', sans-serif", size: 12 },
          },
        },
      },
      scales: {
        y: {
          min: 0,
          max: 42,
          grid: { color: CHART_PALETTE.grid },
          ticks: {
            color: CHART_PALETTE.text,
            font: { family: "'IBM Plex Mono', monospace", size: 11 },
          },
        },
        x: {
          grid: { display: false },
          ticks: {
            color: CHART_PALETTE.text,
            font: { family: "'IBM Plex Sans', sans-serif", size: 11 },
          },
        },
      },
    },
  });
}

function renderCauseBarChart(canvasId, recurringCauses) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !Array.isArray(recurringCauses) || recurringCauses.length === 0 || typeof Chart === "undefined") {
    return null;
  }

  return new Chart(canvas, {
    type: "bar",
    data: {
      labels: recurringCauses.map((c) => c.name),
      datasets: [
        {
          label: "Occurrences",
          data: recurringCauses.map((c) => c.count),
          backgroundColor: CHART_PALETTE.teal,
          borderRadius: 6,
          barThickness: 20,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: BASE_TOOLTIP },
      scales: {
        x: {
          beginAtZero: true,
          ticks: {
            stepSize: 1,
            color: CHART_PALETTE.text,
            font: { family: "'IBM Plex Mono', monospace", size: 11 },
          },
          grid: { color: CHART_PALETTE.grid },
        },
        y: {
          grid: { display: false },
          ticks: {
            color: CHART_PALETTE.dark,
            font: { family: "'IBM Plex Sans', sans-serif", size: 12 },
          },
        },
      },
    },
  });
}

function renderDassRadarChart(canvasId, stress, anxiety, depression) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || typeof Chart === "undefined") return null;

  return new Chart(canvas, {
    type: "radar",
    data: {
      labels: ["Stress", "Anxiety", "Depression"],
      datasets: [
        {
          label: "Your Subscale Scores",
          data: [stress, anxiety, depression],
          borderColor: CHART_PALETTE.teal,
          backgroundColor: CHART_PALETTE.tealSoft,
          borderWidth: 2.2,
          pointBackgroundColor: CHART_PALETTE.teal,
          pointRadius: 4,
        },
        {
          label: "Moderate Threshold",
          data: [19, 10, 14],
          borderColor: CHART_PALETTE.amber,
          backgroundColor: "transparent",
          borderDash: [4, 4],
          borderWidth: 1.6,
          pointRadius: 2.5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        tooltip: BASE_TOOLTIP,
        legend: {
          position: "bottom",
          labels: {
            boxWidth: 10,
            color: CHART_PALETTE.dark,
            font: { family: "'IBM Plex Sans', sans-serif", size: 11.5 },
          },
        },
      },
      scales: {
        r: {
          min: 0,
          max: 42,
          ticks: {
            stepSize: 14,
            backdropColor: "transparent",
            color: CHART_PALETTE.text,
            font: { family: "'IBM Plex Mono', monospace", size: 10 },
          },
          grid: { color: CHART_PALETTE.grid },
          angleLines: { color: CHART_PALETTE.grid },
          pointLabels: {
            color: CHART_PALETTE.dark,
            font: { family: "'IBM Plex Sans', sans-serif", size: 12, weight: "600" },
          },
        },
      },
    },
  });
}

function renderProbabilityBarChart(canvasId, items, labelKey, colorHex) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !Array.isArray(items) || items.length === 0 || typeof Chart === "undefined") {
    return null;
  }

  return new Chart(canvas, {
    type: "bar",
    data: {
      labels: items.map((i) => i[labelKey]),
      datasets: [
        {
          label: "Confidence (%)",
          data: items.map((i) => i.confidence),
          backgroundColor: colorHex || CHART_PALETTE.cobalt,
          borderRadius: 6,
          barThickness: 18,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: BASE_TOOLTIP },
      scales: {
        x: {
          min: 0,
          max: 100,
          grid: { color: CHART_PALETTE.grid },
          ticks: {
            callback: (v) => `${v}%`,
            color: CHART_PALETTE.text,
            font: { family: "'IBM Plex Mono', monospace", size: 11 },
          },
        },
        y: {
          grid: { display: false },
          ticks: {
            color: CHART_PALETTE.dark,
            font: { family: "'IBM Plex Sans', sans-serif", size: 12 },
          },
        },
      },
    },
  });
}
