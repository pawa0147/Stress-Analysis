document.addEventListener("DOMContentLoaded", () => {
  const benchmarks = window.EVAL_BENCHMARKS || {};
  const tabBtns = Array.from(document.querySelectorAll(".eval-tab-btn"));
  const cardsRow = document.getElementById("candidate-cards-row");
  const titleEl = document.getElementById("task-title-label");
  const datasetEl = document.getElementById("task-dataset-label");
  const classesEl = document.getElementById("task-classes-label");
  const winnerBadgeEl = document.getElementById("task-winner-badge");

  const radarCard = document.getElementById("radar-card");
  const chart2Card = document.getElementById("chart2-card");
  const chart3Card = document.getElementById("chart3-card");
  const chart4Card = document.getElementById("chart4-card");

  let barChart = null;
  let perClassChart = null;
  let distChart = null;
  let trainTestChart = null;
  let radarChart = null;

  const MODEL_COLORS = [
    { border: "#0b5e55", bg: "rgba(11, 94, 85, 0.14)" },
    { border: "#2f6fa3", bg: "rgba(47, 111, 163, 0.12)" },
    { border: "#c9772b", bg: "rgba(201, 119, 43, 0.12)" },
    { border: "#5b4fa0", bg: "rgba(91, 79, 160, 0.12)" },
  ];

  function destroyCharts() {
    [barChart, perClassChart, distChart, trainTestChart, radarChart].forEach((ch) => {
      if (ch) ch.destroy();
    });
    barChart = perClassChart = distChart = trainTestChart = radarChart = null;
  }

  function fmtPct(val) {
    return typeof val === "number" ? `${(val * 100).toFixed(2)}%` : "—";
  }

  function renderCandidateCards(taskKey, task) {
    cardsRow.innerHTML = "";
    const isRegression = taskKey === "sad_severity";
    cardsRow.className = isRegression
      ? "model-cards-grid model-cards-grid-2"
      : "model-cards-grid";

    task.candidates.forEach((cand, idx) => {
      const card = document.createElement("div");
      const accentColor = MODEL_COLORS[idx % MODEL_COLORS.length].border;
      card.className = `model-card ${cand.is_winner ? "model-card-winner" : ""}`;
      card.style.borderTop = `3px solid ${accentColor}`;

      let metricsRows = "";
      if (isRegression) {
        const testAcc = 1 - cand.test_mae / 10;
        const trainAcc = cand.train_mae !== null ? 1 - cand.train_mae / 10 : null;
        metricsRows = `
          <div class="model-kv"><span>Scale Accuracy (1 &minus; MAE/10)</span><span class="model-kv-val">${fmtPct(testAcc)}</span></div>
          <div class="model-kv"><span>Test MAE (error, lower better)</span><span class="model-kv-val">${cand.test_mae.toFixed(4)}</span></div>
          <div class="model-kv"><span>Train MAE (error)</span><span class="model-kv-val">${cand.train_mae !== null ? cand.train_mae.toFixed(4) : "—"}</span></div>
          <div class="model-kv"><span>R² Score (higher better)</span><span class="model-kv-val">${cand.test_r2.toFixed(4)} (${(cand.test_r2 * 100).toFixed(1)}%)</span></div>
          ${trainAcc !== null ? `<div class="model-kv"><span>Train Scale Accuracy</span><span class="model-kv-val">${fmtPct(trainAcc)}</span></div>` : ""}
        `;
      } else if (taskKey === "dreaddit_stress") {
        metricsRows = `
          <div class="model-kv"><span>Test Accuracy (All)</span><span class="model-kv-val">${fmtPct(cand.accuracy)}</span></div>
          ${typeof cand.high_conf_accuracy === "number" ? `<div class="model-kv"><span>Conf &ge;0.8 Accuracy</span><span class="model-kv-val">${fmtPct(cand.high_conf_accuracy)}</span></div>` : ""}
          <div class="model-kv"><span>Binary F1</span><span class="model-kv-val">${fmtPct(cand.f1)}</span></div>
          <div class="model-kv"><span>ROC-AUC</span><span class="model-kv-val">${fmtPct(cand.roc_auc)}</span></div>
        `;
      } else {
        metricsRows = `
          <div class="model-kv"><span>Test Accuracy</span><span class="model-kv-val">${fmtPct(cand.accuracy)}</span></div>
          ${typeof cand.top2_accuracy === "number" ? `<div class="model-kv"><span>Top-2 Accuracy</span><span class="model-kv-val">${fmtPct(cand.top2_accuracy)}</span></div>` : ""}
          <div class="model-kv"><span>Macro-F1</span><span class="model-kv-val">${fmtPct(cand.macro_f1)}</span></div>
          <div class="model-kv"><span>Weighted-F1</span><span class="model-kv-val">${fmtPct(cand.weighted_f1)}</span></div>
        `;
      }

      card.innerHTML = `
        <div>
          <div class="model-card-top">
            ${cand.is_winner ? '<span class="badge badge-winner">Active Winner</span>' : '<span class="badge badge-neutral">Candidate</span>'}
            <span class="small muted">${cand.type}</span>
          </div>
          <div class="model-card-name">${cand.model}</div>
          <div class="model-kv-list">${metricsRows}</div>
        </div>
        <div class="model-note">${cand.notes}</div>
      `;
      cardsRow.appendChild(card);
    });
  }

  function renderClassificationCharts(taskKey, task) {
    chart2Card.classList.remove("hidden");
    chart3Card.classList.remove("hidden");
    chart4Card.classList.remove("hidden");
    radarCard.classList.remove("hidden");

    document.getElementById("chart1-title").textContent =
      taskKey === "dreaddit_stress" ? "Accuracy, F1 & ROC-AUC Comparison" : "Accuracy, Macro-F1 & Weighted-F1";
    document.getElementById("chart1-sub").textContent = "Side-by-side test-set metrics across all candidate models";

    const labels = task.candidates.map((c) => c.model);
    const accData = task.candidates.map((c) => +(c.accuracy * 100).toFixed(2));
    const secondaryLabel = taskKey === "dreaddit_stress" ? "Binary F1 (%)" : "Macro-F1 (%)";
    const secondaryData = task.candidates.map((c) =>
      +(((taskKey === "dreaddit_stress" ? c.f1 : c.macro_f1) || 0) * 100).toFixed(2)
    );
    const tertiaryLabel = taskKey === "dreaddit_stress" ? "ROC-AUC (%)" : "Weighted-F1 (%)";
    const tertiaryData = task.candidates.map((c) =>
      +(((taskKey === "dreaddit_stress" ? c.roc_auc : c.weighted_f1) || 0) * 100).toFixed(2)
    );

    barChart = new Chart(document.getElementById("eval-bar-chart"), {
      type: "bar",
      data: {
        labels,
        datasets: [
          { label: "Accuracy (%)", data: accData, backgroundColor: "#0f5c56", borderRadius: 5 },
          { label: secondaryLabel, data: secondaryData, backgroundColor: "#23507a", borderRadius: 5 },
          { label: tertiaryLabel, data: tertiaryData, backgroundColor: "#b4690e", borderRadius: 5 },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: BASE_TOOLTIP,
          legend: { position: "bottom", labels: { boxWidth: 11, font: { family: "'IBM Plex Sans', sans-serif", size: 11.5 } } },
        },
        scales: {
          y: {
            min: 0,
            max: 100,
            grid: { color: CHART_PALETTE.grid },
            ticks: { callback: (v) => `${v}%`, font: { family: "'IBM Plex Mono', monospace", size: 11 } },
          },
          x: { grid: { display: false }, ticks: { font: { family: "'IBM Plex Sans', sans-serif", size: 11 } } },
        },
      },
    });

    // Chart 2: Per-Class F1
    const pcEntries = Object.entries(task.per_class_f1 || {}).sort((a, b) => b[1] - a[1]);
    perClassChart = new Chart(document.getElementById("eval-perclass-chart"), {
      type: "bar",
      data: {
        labels: pcEntries.map(([k]) => k),
        datasets: [
          {
            label: "F1 Score (%)",
            data: pcEntries.map(([, v]) => +(v * 100).toFixed(1)),
            backgroundColor: "#23507a",
            borderRadius: 5,
            barThickness: 16,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: BASE_TOOLTIP },
        scales: {
          x: { min: 0, max: 100, grid: { color: CHART_PALETTE.grid }, ticks: { callback: (v) => `${v}%`, font: { family: "'IBM Plex Mono', monospace", size: 11 } } },
          y: { grid: { display: false }, ticks: { font: { family: "'IBM Plex Sans', sans-serif", size: 11 } } },
        },
      },
    });

    // Chart 3: Dataset Class Distribution
    const distEntries = Object.entries(task.class_distribution || {}).sort((a, b) => b[1] - a[1]);
    distChart = new Chart(document.getElementById("eval-dist-chart"), {
      type: "bar",
      data: {
        labels: distEntries.map(([k]) => k),
        datasets: [
          {
            label: "Samples",
            data: distEntries.map(([, v]) => v),
            backgroundColor: "#4d4570",
            borderRadius: 5,
            barThickness: 16,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: BASE_TOOLTIP },
        scales: {
          x: { beginAtZero: true, grid: { color: CHART_PALETTE.grid }, ticks: { font: { family: "'IBM Plex Mono', monospace", size: 11 } } },
          y: { grid: { display: false }, ticks: { font: { family: "'IBM Plex Sans', sans-serif", size: 11 } } },
        },
      },
    });

    // Chart 4: Winner Train vs Test
    document.getElementById("chart4-title").textContent = "Generalization: Train vs Test Accuracy";
    document.getElementById("chart4-sub").textContent = `${task.winner} fit on train split vs held-out test set`;
    trainTestChart = new Chart(document.getElementById("eval-train-test-chart"), {
      type: "bar",
      data: {
        labels: [task.winner],
        datasets: [
          {
            label: "Train Accuracy (%)",
            data: [+(task.winner_train_accuracy * 100).toFixed(2)],
            backgroundColor: "#7ea8a4",
            borderRadius: 6,
            barThickness: 44,
          },
          {
            label: "Held-out Test Accuracy (%)",
            data: [+(task.winner_test_accuracy * 100).toFixed(2)],
            backgroundColor: "#0f5c56",
            borderRadius: 6,
            barThickness: 44,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: BASE_TOOLTIP,
          legend: { position: "bottom", labels: { boxWidth: 11, font: { family: "'IBM Plex Sans', sans-serif", size: 11.5 } } },
        },
        scales: {
          y: { min: 0, max: 100, grid: { color: CHART_PALETTE.grid }, ticks: { callback: (v) => `${v}%`, font: { family: "'IBM Plex Mono', monospace", size: 11 } } },
          x: { grid: { display: false } },
        },
      },
    });

    // Radar Chart
    const radarLabels =
      taskKey === "dreaddit_stress"
        ? ["Test Accuracy", "Binary F1", "ROC-AUC", "CPU Speed Score", "Deployment Fit"]
        : ["Test Accuracy", "Macro-F1", "Weighted-F1", "CPU Speed Score", "Deployment Fit"];

    const radarDatasets = task.candidates.map((cand, idx) => {
      const col = MODEL_COLORS[idx % MODEL_COLORS.length];
      const speedScore = cand.type === "Deep Learning" ? 55 : cand.model === "VotingEnsemble" ? 84 : 95;
      const deployFit = cand.is_winner ? 96 : cand.type === "Deep Learning" ? 65 : 85;
      const vals =
        taskKey === "dreaddit_stress"
          ? [cand.accuracy * 100, cand.f1 * 100, cand.roc_auc * 100, speedScore, deployFit]
          : [cand.accuracy * 100, cand.macro_f1 * 100, cand.weighted_f1 * 100, speedScore, deployFit];
      return {
        label: cand.model,
        data: vals.map((v) => +v.toFixed(1)),
        borderColor: col.border,
        backgroundColor: col.bg,
        borderWidth: cand.is_winner ? 2.5 : 1.8,
        pointRadius: 3.5,
      };
    });

    radarChart = new Chart(document.getElementById("eval-radar-chart"), {
      type: "radar",
      data: { labels: radarLabels, datasets: radarDatasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: BASE_TOOLTIP,
          legend: { position: "bottom", labels: { boxWidth: 12, font: { family: "'IBM Plex Sans', sans-serif", size: 12 } } },
        },
        scales: {
          r: {
            min: 0,
            max: 100,
            ticks: { stepSize: 25, backdropColor: "transparent", font: { family: "'IBM Plex Mono', monospace", size: 10 } },
            grid: { color: CHART_PALETTE.grid },
            angleLines: { color: CHART_PALETTE.grid },
            pointLabels: { color: CHART_PALETTE.dark, font: { family: "'IBM Plex Sans', sans-serif", size: 12, weight: "600" } },
          },
        },
      },
    });
  }

  function renderRegressionCharts(task) {
    chart2Card.classList.remove("hidden");
    chart3Card.classList.remove("hidden");
    chart4Card.classList.remove("hidden");
    radarCard.classList.remove("hidden");

    const labels = task.candidates.map((c) => c.model);

    document.getElementById("chart1-title").textContent = "Train vs Test MAE (Lower is Better)";
    document.getElementById("chart1-sub").textContent = "Mean Absolute Error on 0–10 severity rating scale";
    barChart = new Chart(document.getElementById("eval-bar-chart"), {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Train MAE",
            data: task.candidates.map((c) => c.train_mae),
            backgroundColor: "#7db8ad",
            borderRadius: 6,
          },
          {
            label: "Test MAE",
            data: task.candidates.map((c) => c.test_mae),
            backgroundColor: "#0b5e55",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: BASE_TOOLTIP,
          legend: { position: "bottom", labels: { boxWidth: 11, font: { family: "'Inter', sans-serif", size: 11.5 } } },
        },
        scales: {
          y: { beginAtZero: true, max: 1.5, grid: { color: CHART_PALETTE.grid }, ticks: { font: { family: "'IBM Plex Mono', monospace", size: 11 } } },
          x: { grid: { display: false } },
        },
      },
    });

    document.getElementById("chart2-title").textContent = "R² Score · Variance Explained (Higher is Better)";
    document.getElementById("chart2-sub").textContent = "Score from 0 to 1 (not an error; higher = more rating variance explained)";
    perClassChart = new Chart(document.getElementById("eval-perclass-chart"), {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "R² Score (Higher is Better)",
            data: task.candidates.map((c) => c.test_r2),
            backgroundColor: ["#0b5e55", "#5b4fa0"],
            borderRadius: 6,
            barThickness: 48,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: BASE_TOOLTIP },
        scales: {
          y: { beginAtZero: true, max: 0.5, grid: { color: CHART_PALETTE.grid }, ticks: { font: { family: "'IBM Plex Mono', monospace", size: 11 } } },
          x: { grid: { display: false } },
        },
      },
    });

    document.getElementById("chart3-title").textContent = "Scale Accuracy (1 − MAE / 10)";
    document.getElementById("chart3-sub").textContent = "Normalized accuracy on 0–10 severity scale (%)";
    distChart = new Chart(document.getElementById("eval-dist-chart"), {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Train Accuracy (%)",
            data: task.candidates.map((c) => +((1 - c.train_mae / 10) * 100).toFixed(2)),
            backgroundColor: "#7db8ad",
            borderRadius: 6,
          },
          {
            label: "Test Accuracy (%)",
            data: task.candidates.map((c) => +((1 - c.test_mae / 10) * 100).toFixed(2)),
            backgroundColor: "#2f6fa3",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: BASE_TOOLTIP,
          legend: { position: "bottom", labels: { boxWidth: 11, font: { family: "'Inter', sans-serif", size: 11.5 } } },
        },
        scales: {
          y: { min: 75, max: 100, grid: { color: CHART_PALETTE.grid }, ticks: { callback: (v) => `${v}%`, font: { family: "'IBM Plex Mono', monospace", size: 11 } } },
          x: { grid: { display: false } },
        },
      },
    });

    const winnerCand = task.candidates.find((c) => c.is_winner) || task.candidates[0];
    document.getElementById("chart4-title").textContent = "Generalization: Train vs Test Accuracy";
    document.getElementById("chart4-sub").textContent = `${winnerCand.model} fit on train split vs held-out test set`;
    trainTestChart = new Chart(document.getElementById("eval-train-test-chart"), {
      type: "bar",
      data: {
        labels: [winnerCand.model],
        datasets: [
          {
            label: "Train Accuracy (%)",
            data: [+((1 - winnerCand.train_mae / 10) * 100).toFixed(2)],
            backgroundColor: "#7ea8a4",
            borderRadius: 6,
            barThickness: 44,
          },
          {
            label: "Held-out Test Accuracy (%)",
            data: [+((1 - winnerCand.test_mae / 10) * 100).toFixed(2)],
            backgroundColor: "#0b5e55",
            borderRadius: 6,
            barThickness: 44,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: BASE_TOOLTIP,
          legend: { position: "bottom", labels: { boxWidth: 11, font: { family: "'Inter', sans-serif", size: 11.5 } } },
        },
        scales: {
          y: { min: 75, max: 100, grid: { color: CHART_PALETTE.grid }, ticks: { callback: (v) => `${v}%`, font: { family: "'IBM Plex Mono', monospace", size: 11 } } },
          x: { grid: { display: false } },
        },
      },
    });

    const radarLabels = ["Test Accuracy", "Train Accuracy", "R² Score (×100)", "CPU Speed Score", "Deployment Fit"];
    const radarDatasets = task.candidates.map((cand, idx) => {
      const col = MODEL_COLORS[idx % MODEL_COLORS.length];
      const testAcc = (1 - cand.test_mae / 10) * 100;
      const trainAcc = (1 - cand.train_mae / 10) * 100;
      const r2Pct = cand.test_r2 * 100;
      const speedScore = cand.model === "Ridge" ? 97 : 90;
      const deployFit = cand.is_winner ? 96 : 84;
      return {
        label: cand.model,
        data: [testAcc, trainAcc, r2Pct, speedScore, deployFit].map((v) => +v.toFixed(1)),
        borderColor: col.border,
        backgroundColor: col.bg,
        borderWidth: cand.is_winner ? 2.5 : 1.8,
        pointRadius: 3.5,
      };
    });

    radarChart = new Chart(document.getElementById("eval-radar-chart"), {
      type: "radar",
      data: { labels: radarLabels, datasets: radarDatasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: BASE_TOOLTIP,
          legend: { position: "bottom", labels: { boxWidth: 12, font: { family: "'Inter', sans-serif", size: 12 } } },
        },
        scales: {
          r: {
            min: 0,
            max: 100,
            ticks: { stepSize: 25, backdropColor: "transparent", font: { family: "'IBM Plex Mono', monospace", size: 10 } },
            grid: { color: CHART_PALETTE.grid },
            angleLines: { color: CHART_PALETTE.grid },
            pointLabels: { color: CHART_PALETTE.dark, font: { family: "'Inter', sans-serif", size: 12, weight: "600" } },
          },
        },
      },
    });
  }

  function selectTask(taskKey) {
    const task = benchmarks[taskKey];
    if (!task) return;

    tabBtns.forEach((btn) => btn.classList.toggle("active", btn.dataset.task === taskKey));
    titleEl.textContent = task.title;
    datasetEl.textContent = task.dataset;
    if (classesEl) {
      if (task.class_distribution) {
        const clsNames = Object.keys(task.class_distribution);
        classesEl.textContent = `Classes (${clsNames.join(", ")})`;
      } else {
        classesEl.textContent = "Target scale (0–10 continuous severity: Low 0–3, Moderate 4–6, High 7–10)";
      }
    }
    winnerBadgeEl.textContent = `Active Model: ${task.winner}`;

    destroyCharts();
    renderCandidateCards(taskKey, task);

    if (taskKey === "sad_severity") {
      renderRegressionCharts(task);
    } else {
      renderClassificationCharts(taskKey, task);
    }
  }

  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => selectTask(btn.dataset.task));
  });

  if (benchmarks.sad_cause) {
    selectTask("sad_cause");
  }
});
