document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("assessment-form");
  const questionCards = Array.from(document.querySelectorAll(".question-card"));
  const sideTabs = Array.from(document.querySelectorAll("[data-step-tab]"));
  const mobItems = Array.from(document.querySelectorAll("[data-mob-step]"));

  const dassActiveView = document.getElementById("dass-active-view");
  const partFlashView = document.getElementById("part-flash-view");
  const contextView = document.getElementById("context-view");

  const partQMeta = document.getElementById("part-q-meta");
  const progressText = document.getElementById("dass-progress");
  const mobTotalText = document.getElementById("mobile-total-answered");
  const segEls = Array.from(document.querySelectorAll("#part-segments .checkin-seg"));
  const qStage = document.getElementById("question-stage");
  const qTextEl = document.getElementById("current-q-text");
  const helpBtn = document.getElementById("q-help-btn");
  const helpBox = document.getElementById("question-help-box");
  const helpEnEl = document.getElementById("q-help-en");
  const helpMrEl = document.getElementById("q-help-mr");
  const optBtns = Array.from(document.querySelectorAll(".checkin-opt-btn"));

  const backBtn = document.getElementById("q-back-btn");
  const waitPill = document.getElementById("q-wait-pill");
  const nextBtn = document.getElementById("q-next-btn");
  const answerHint = document.getElementById("answer-hint");

  const flashTitle = document.getElementById("flash-title");
  const flashSub = document.getElementById("flash-sub");
  const flashBar = document.getElementById("flash-bar");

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

  const questions = questionCards.map((card) => ({
    id: card.dataset.itemId,
    part: Number(card.dataset.part),
    text: card.dataset.text,
    help: card.dataset.help || "",
  }));

  let qIndex = 0;
  let inContext = false;
  let stageTimerIds = [];
  const startTimeMs = Date.now();

  function getElapsedSeconds() {
    return Math.max(1, Math.round((Date.now() - startTimeMs) / 1000));
  }

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove("hidden");
  }

  function hideError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
  }

  function getSelectedValue(itemId) {
    const checked = form.querySelector(`input[name="dass_${itemId}"]:checked`);
    return checked ? checked.value : null;
  }

  function setSelectedValue(itemId, val) {
    const input = form.querySelector(`input[name="dass_${itemId}"][value="${val}"]`);
    if (input) input.checked = true;
  }

  function updateProgressUI() {
    let totalAnswered = 0;
    const partCounts = [0, 0, 0];

    for (const q of questions) {
      if (getSelectedValue(q.id) !== null) {
        totalAnswered += 1;
        partCounts[q.part] += 1;
      }
    }

    const activeStep = inContext ? 3 : Math.floor(qIndex / 7);

    for (let i = 0; i < 3; i++) {
      const pct = Math.round((partCounts[i] / 7) * 100);
      const countEl = document.querySelector(`[data-part-count="${i}"]`);
      if (countEl) countEl.textContent = `${partCounts[i]} of 7`;

      const sideBar = document.querySelector(`[data-side-bar="${i}"]`);
      if (sideBar) sideBar.style.width = `${pct}%`;

      const mobBar = document.querySelector(`[data-mob-bar="${i}"]`);
      if (mobBar) mobBar.style.width = `${pct}%`;

      const circle = document.querySelector(`[data-side-circle="${i}"]`);
      const isDone = partCounts[i] === 7 && i !== activeStep;
      if (circle) circle.textContent = isDone ? "✓" : String(i + 1);

      if (sideTabs[i]) {
        sideTabs[i].classList.toggle("active", i === activeStep);
        sideTabs[i].classList.toggle("done", isDone);
      }
      if (mobItems[i]) {
        mobItems[i].classList.toggle("active", i === activeStep);
      }
    }

    const textReady = textArea.value.trim().length >= 10;
    if (contextTabStatus) {
      contextTabStatus.textContent = textReady ? "Ready" : "Pending";
    }
    const ctxSideBar = document.querySelector('[data-side-bar="3"]');
    if (ctxSideBar) ctxSideBar.style.width = textReady ? "100%" : "0%";
    const ctxMobBar = document.querySelector('[data-mob-bar="3"]');
    if (ctxMobBar) ctxMobBar.style.width = textReady ? "100%" : "0%";
    if (sideTabs[3]) {
      sideTabs[3].classList.toggle("active", activeStep === 3);
      sideTabs[3].classList.toggle("done", textReady && activeStep !== 3);
    }
    if (mobItems[3]) {
      mobItems[3].classList.toggle("active", activeStep === 3);
    }

    progressText.textContent = `${totalAnswered} of ${questions.length} answered`;
    if (mobTotalText) mobTotalText.textContent = `${totalAnswered} of ${questions.length}`;
  }

  function renderQuestion(animate = true) {
    hideError();
    inContext = false;
    contextView.classList.add("hidden");
    partFlashView.classList.add("hidden");
    dassActiveView.classList.remove("hidden");

    const q = questions[qIndex];
    const partNum = Math.floor(qIndex / 7) + 1;
    const posInPart = (qIndex % 7) + 1;

    partQMeta.textContent = `Question ${posInPart} of 7`;
    qTextEl.textContent = q.text;

    if (helpBox && helpBtn && helpEnEl && helpMrEl) {
      if (animate) {
        helpBox.classList.add("hidden");
        helpBtn.setAttribute("aria-expanded", "false");
        helpBtn.classList.remove("active");
      }
      const match = q.help.match(/^(.*?)\s*\(([^)]+)\)\s*$/);
      if (match) {
        helpEnEl.textContent = match[1].trim();
        helpMrEl.textContent = match[2].trim();
        helpMrEl.classList.remove("hidden");
      } else {
        helpEnEl.textContent = q.help;
        helpMrEl.textContent = "";
        helpMrEl.classList.add("hidden");
      }
    }

    if (animate && qStage) {
      qStage.style.animation = "none";
      void qStage.offsetWidth;
      qStage.style.animation = "";
    }

    // Update 7-segment bar for current part
    const partStart = (partNum - 1) * 7;
    segEls.forEach((seg, idx) => {
      const item = questions[partStart + idx];
      const answered = item && getSelectedValue(item.id) !== null;
      seg.classList.toggle("done", Boolean(answered));
      seg.classList.toggle("current", idx === posInPart - 1 && !answered);
    });

    const currentVal = getSelectedValue(q.id);
    optBtns.forEach((btn) => {
      btn.classList.toggle("selected", btn.dataset.val === currentVal);
    });

    // Back button only allowed within the current part (never back to a completed part)
    if (posInPart === 1) {
      backBtn.classList.add("hidden");
    } else {
      backBtn.classList.remove("hidden");
    }

    // Next / Finish / Wait button state
    if (currentVal !== null) {
      waitPill.classList.add("hidden");
      nextBtn.classList.remove("hidden");
      answerHint.classList.add("hidden");
      if (posInPart === 7) {
        nextBtn.textContent = `Finish Part ${partNum}`;
      } else {
        nextBtn.textContent = "Next";
      }
    } else {
      waitPill.classList.remove("hidden");
      nextBtn.classList.add("hidden");
      answerHint.classList.remove("hidden");
    }

    updateProgressUI();
  }

  function showPartFlash(completedPart, onComplete) {
    dassActiveView.classList.add("hidden");
    partFlashView.classList.remove("hidden");
    flashTitle.textContent = `Part ${completedPart} complete`;
    flashSub.textContent =
      completedPart < 3
        ? `Taking you to Part ${completedPart + 1} of 3`
        : "Taking you to Written reflection";
    flashBar.style.width = "0%";
    requestAnimationFrame(() => {
      flashBar.style.width = "100%";
    });
    setTimeout(onComplete, 1050);
  }

  function showContextStep() {
    hideError();
    inContext = true;
    dassActiveView.classList.add("hidden");
    partFlashView.classList.add("hidden");
    contextView.classList.remove("hidden");
    updateProgressUI();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  if (helpBtn && helpBox) {
    helpBtn.addEventListener("click", () => {
      const willOpen = helpBox.classList.contains("hidden");
      helpBox.classList.toggle("hidden", !willOpen);
      helpBtn.setAttribute("aria-expanded", String(willOpen));
      helpBtn.classList.toggle("active", willOpen);
    });
  }

  optBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const q = questions[qIndex];
      setSelectedValue(q.id, btn.dataset.val);
      renderQuestion(false);
    });
  });

  nextBtn.addEventListener("click", () => {
    const partNum = Math.floor(qIndex / 7) + 1;
    const posInPart = (qIndex % 7) + 1;
    if (posInPart === 7) {
      // Ensure all 7 questions in current part are answered before advancing
      const partStart = (partNum - 1) * 7;
      for (let i = partStart; i < partStart + 7; i++) {
        if (getSelectedValue(questions[i].id) === null) {
          qIndex = i;
          renderQuestion(true);
          showError("Please answer all 7 questions in this part before continuing.");
          return;
        }
      }
      if (qIndex === questions.length - 1) {
        showPartFlash(3, () => showContextStep());
      } else {
        const nextIdx = qIndex + 1;
        showPartFlash(partNum, () => {
          qIndex = nextIdx;
          renderQuestion(true);
        });
      }
    } else {
      qIndex += 1;
      renderQuestion(true);
    }
  });

  backBtn.addEventListener("click", () => {
    const posInPart = (qIndex % 7) + 1;
    if (posInPart > 1) {
      qIndex -= 1;
      renderQuestion(true);
    }
  });

  textArea.addEventListener("input", () => {
    const len = textArea.value.trim().length;
    charCountEl.textContent = `${len} characters`;
    updateProgressUI();
  });

  function setPipelineState(activeIdx) {
    pipeSteps.forEach((el, idx) => {
      if (!el) return;
      el.classList.remove("active", "done");
      if (idx < activeIdx) el.classList.add("done");
      else if (idx === activeIdx) el.classList.add("active");
    });
  }

  function startProcessingOverlay() {
    overlay.classList.remove("hidden");
    setPipelineState(0);
    liveText.textContent = "Stage 1: Scoring your DASS-42 responses...";

    stageTimerIds.push(
      setTimeout(() => {
        setPipelineState(1);
        liveText.textContent = "Stages 2 & 3: Running SAD & Dreaddit models in parallel...";
      }, 450)
    );

    stageTimerIds.push(
      setTimeout(() => {
        setPipelineState(2);
        liveText.textContent = "Stage 4: Evaluating returning-user stress history...";
      }, 1150)
    );
  }

  function stopProcessingOverlay() {
    stageTimerIds.forEach((id) => clearTimeout(id));
    stageTimerIds = [];
    overlay.classList.add("hidden");
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideError();

    const responses = {};
    for (const q of questions) {
      const val = getSelectedValue(q.id);
      if (val === null) {
        qIndex = questions.indexOf(q);
        renderQuestion(true);
        showError("Please answer all 21 questions before submitting.");
        return;
      }
      responses[q.id] = Number(val);
    }

    const text = textArea.value.trim();
    if (text.length < 10) {
      showError("Please write at least 10 characters describing what has been stressing you.");
      textArea.focus();
      return;
    }

    runBtn.disabled = true;
    const durationSeconds = getElapsedSeconds();
    startProcessingOverlay();

    try {
      const resp = await fetch("/api/assess", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          responses,
          text,
          form_variant: form.dataset.formVariant || "Rotated DASS-42 (21-Item)",
          duration_seconds: durationSeconds,
        }),
      });
      const data = await resp.json();
      if (!resp.ok || !data.ok) {
        throw new Error(data.error || "Assessment request failed.");
      }

      setPipelineState(3);
      liveText.textContent = "Report compiled! Redirecting...";
      window.location.href = data.report_url || data.redirect;
    } catch (err) {
      stopProcessingOverlay();
      runBtn.disabled = false;
      showError(err.message || "Could not complete assessment.");
    }
  });

  renderQuestion(false);
});
