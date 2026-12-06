document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("assessment-form");
  const steps = Array.from(document.querySelectorAll(".wizard-step"));
  const stepTabs = Array.from(document.querySelectorAll("[data-step-tab]"));
  const questionCards = Array.from(document.querySelectorAll(".question-card"));
  const progressText = document.getElementById("dass-progress");
  const progressFill = document.getElementById("overall-progress-fill");
  const contextTabStatus = document.getElementById("context-tab-status");
  const errorBox = document.getElementById("form-error");
  const textArea = document.getElementById("stress-text");
  const charCountEl = document.getElementById("char-count");
  const runBtn = document.getElementById("run-btn");

  const overlay = document.getElementById("processing-overlay");
  const liveText = document.getElementById("proc-live-text");
  const pipeSteps = [
    document.getElementById("pipe-step-1"),
    document.getElementById("pipe-step-2"),
    document.getElementById("pipe-step-3"),
    document.getElementById("pipe-step-4"),
  ];

  let currentStep = 0;
  let stageTimerIds = [];

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove("hidden");
  }

  function hideError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
  }

  function updateCountsAndBars() {
    let totalAnswered = 0;
    const partCounts = [0, 0, 0];

    for (const card of questionCards) {
      const id = card.dataset.itemId;
      const partIdx = Number(card.dataset.part);
      const checked = form.querySelector(`input[name="dass_${id}"]:checked`);
      if (checked) {
        totalAnswered += 1;
        partCounts[partIdx] += 1;
        card.classList.add("answered");
        card.classList.remove("needs-attention");
      } else {
        card.classList.remove("answered");
      }
    }

    for (let i = 0; i < 3; i++) {
      const badge = document.querySelector(`[data-part-count="${i}"]`);
      if (badge) badge.textContent = `${partCounts[i]}/7`;
      const tab = stepTabs[i];
      if (tab) {
        tab.classList.toggle("done", partCounts[i] === 7 && i !== currentStep);
      }
    }

    const textReady = textArea.value.trim().length >= 10;
    if (contextTabStatus) {
      contextTabStatus.textContent = textReady ? "Ready" : "Pending";
    }
    if (stepTabs[3]) {
      stepTabs[3].classList.toggle("done", textReady && currentStep !== 3);
    }

    progressText.textContent = `${totalAnswered} / ${questionCards.length} answered`;
    const pct = Math.round(((totalAnswered + (textReady ? 1 : 0)) / (questionCards.length + 1)) * 100);
    progressFill.style.width = `${pct}%`;
  }

  function goToStep(targetIndex) {
    hideError();
    currentStep = targetIndex;
    steps.forEach((sec, idx) => sec.classList.toggle("hidden", idx !== targetIndex));
    stepTabs.forEach((tab, idx) => tab.classList.toggle("active", idx === targetIndex));
    updateCountsAndBars();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function validatePart(partIdx) {
    const partCards = questionCards.filter((c) => Number(c.dataset.part) === partIdx);
    let firstMissing = null;
    for (const card of partCards) {
      const id = card.dataset.itemId;
      const checked = form.querySelector(`input[name="dass_${id}"]:checked`);
      if (!checked) {
        card.classList.add("needs-attention");
        if (!firstMissing) firstMissing = card;
      } else {
        card.classList.remove("needs-attention");
      }
    }
    if (firstMissing) {
      showError("Please select an option (0–3) for all 7 questions in this section before continuing.");
      firstMissing.scrollIntoView({ behavior: "smooth", block: "center" });
      return false;
    }
    return true;
  }

  document.querySelectorAll(".next-step-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const partIdx = Number(btn.dataset.current);
      const nextIdx = Number(btn.dataset.next);
      if (validatePart(partIdx)) {
        goToStep(nextIdx);
      }
    });
  });

  document.querySelectorAll(".prev-step-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const prevIdx = Number(btn.dataset.prev);
      goToStep(prevIdx);
    });
  });

  form.addEventListener("change", () => {
    hideError();
    updateCountsAndBars();
  });

  textArea.addEventListener("input", () => {
    charCountEl.textContent = `${textArea.value.trim().length} characters`;
    updateCountsAndBars();
  });

  function setPipelineVisual(activeIdx, statusMessage) {
    liveText.textContent = statusMessage;
    pipeSteps.forEach((el, idx) => {
      if (!el) return;
      const dot = el.querySelector(".pipeline-dot");
      if (idx < activeIdx) {
        el.classList.remove("active");
        el.classList.add("done");
        if (dot) dot.textContent = "✓";
      } else if (idx === activeIdx) {
        el.classList.add("active");
        el.classList.remove("done");
        if (dot) dot.textContent = String(idx + 1);
      } else {
        el.classList.remove("active", "done");
        if (dot) dot.textContent = String(idx + 1);
      }
    });
  }

  function startProcessingIndicators() {
    stageTimerIds.forEach(clearTimeout);
    stageTimerIds = [];
    overlay.classList.remove("hidden");

    setPipelineVisual(0, "Scoring Stage 1 DASS responses across Stress, Anxiety, and Depression...");
    stageTimerIds.push(
      setTimeout(() => {
        setPipelineVisual(1, "Executing Stage 2 (SAD) and Stage 3 (Dreaddit) models concurrently...");
      }, 450)
    );
    stageTimerIds.push(
      setTimeout(() => {
        setPipelineVisual(2, "Querying saved check-ins for Stage 4 long-term trend analysis...");
      }, 1100)
    );
    stageTimerIds.push(
      setTimeout(() => {
        setPipelineVisual(3, "Generating your final report and saving record...");
      }, 1800)
    );
  }

  function stopProcessingIndicators() {
    stageTimerIds.forEach(clearTimeout);
    stageTimerIds = [];
    overlay.classList.add("hidden");
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideError();

    const responses = {};
    for (const card of questionCards) {
      const id = card.dataset.itemId;
      const checked = form.querySelector(`input[name="dass_${id}"]:checked`);
      if (!checked) {
        goToStep(Number(card.dataset.part));
        showError("Please complete all DASS questions before generating your report.");
        return;
      }
      responses[id] = Number(checked.value);
    }

    const text = textArea.value.trim();
    if (text.length < 10) {
      showError("Please write at least 10 characters describing what is causing stress.");
      textArea.focus();
      return;
    }

    runBtn.disabled = true;
    startProcessingIndicators();

    try {
      const resp = await fetch("/api/assess", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          responses,
          text,
          form_variant: form.dataset.formVariant,
        }),
      });
      const data = await resp.json();
      if (!resp.ok || !data.ok) {
        throw new Error(data.error || "Assessment failed.");
      }

      setPipelineVisual(4, "Report ready. Opening your results...");
      window.location.href = data.report_url;
    } catch (err) {
      stopProcessingIndicators();
      showError(err.message || "Unexpected error during analysis.");
      runBtn.disabled = false;
    }
  });

  updateCountsAndBars();
});
