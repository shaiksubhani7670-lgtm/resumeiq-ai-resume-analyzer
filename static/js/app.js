/* ==========================================================================
   RESUMEIQ — VOID & EMBER CLIENT CONTROLLER
   ========================================================================== */

(() => {
  const $ = (id) => document.getElementById(id);

  function getCsrfToken() {
    return document.querySelector('meta[name="csrf-token"]')?.getAttribute("content") || "";
  }

  function showToast(message) {
    const container = $("toastContainer");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3800);
  }

  function setLoading(visible, text = "Analyzing resume and job requirements...") {
    const overlay = $("loadingOverlay");
    if (!overlay) return;
    const lbl = $("loadingText");
    if (lbl) lbl.textContent = text;
    overlay.classList.toggle("hidden", !visible);
  }

  function initNavigation() {
    const landingBtn = $("landingMobileBtn");
    const landingDrawer = $("landingMobileDrawer");
    if (landingBtn && landingDrawer) {
      landingBtn.addEventListener("click", () => {
        landingDrawer.classList.toggle("hidden");
      });
    }

    const railBtn = $("railToggleBtn");
    const sideRail = $("sideRail");
    const backdrop = $("railBackdrop");
    if (railBtn && sideRail && backdrop) {
      const toggleRail = (open) => {
        sideRail.classList.toggle("open", open);
        backdrop.classList.toggle("hidden", !open);
      };
      railBtn.addEventListener("click", () => toggleRail(!sideRail.classList.contains("open")));
      backdrop.addEventListener("click", () => toggleRail(false));
    }
  }

  function initAuthForms() {
    document.querySelectorAll(".toggle-pw-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = $(btn.dataset.target);
        if (!input) return;
        const isPw = input.type === "password";
        input.type = isPw ? "text" : "password";
        btn.textContent = isPw ? "HIDE" : "SHOW";
      });
    });

    const signupForm = $("signupForm");
    if (signupForm) {
      signupForm.addEventListener("submit", () => {
        setLoading(true, "Creating your private account...");
      });
    }

    const signinForm = $("signinForm");
    if (signinForm) {
      signinForm.addEventListener("submit", () => {
        setLoading(true, "Signing you in...");
      });
    }
  }

  function initAnalyzePage() {
    const form = document.querySelector('#analyzeForm[data-page="analyze"]');
    if (!form) return;

    let useSample = false;
    const resumeInput = $("resumeInput");
    const savedSelect = $("savedResumeSelect");
    const dropZone = $("dropZone");
    const dropZoneTitle = $("dropZoneTitle");
    const dropZoneMeta = $("dropZoneMeta");
    const fileDetailsBar = $("fileDetailsBar");
    const fileDetailsText = $("fileDetailsText");
    const previewPane = $("resumePreviewPane");
    const previewBadge = $("previewMetaBadge");
    const jdInput = $("jdInput");
    const jdWordCounter = $("jdWordCounter");
    const jobTitleInput = $("jobTitleInput");
    const companyInput = $("companyInput");

    const savedDefaultRole = localStorage.getItem("resumeiq_default_role");
    if (savedDefaultRole && !jobTitleInput.value) {
      jobTitleInput.value = savedDefaultRole;
    }

    const updateWords = () => {
      const txt = jdInput.value.trim();
      const count = txt ? txt.split(/\s+/).length : 0;
      jdWordCounter.textContent = `${count} word${count === 1 ? "" : "s"}`;
    };

    const resetFileUI = () => {
      useSample = false;
      resumeInput.value = "";
      if (savedSelect) savedSelect.value = "";
      dropZone.classList.remove("has-file");
      dropZoneTitle.textContent = "Drag & drop your PDF resume here";
      dropZoneMeta.textContent = "Maximum 5 MB · Unlocked PDFs with selectable text";
      fileDetailsBar.classList.add("hidden");
      previewBadge.textContent = "Awaiting PDF";
      previewPane.textContent =
        'Upload a PDF resume or click "Use Sample Resume & JD" to inspect extracted text here before running the analysis.';
    };

    const fetchPreview = async (isSample, file = null) => {
      const fd = new FormData();
      fd.append("use_sample", String(isSample));
      if (!isSample && file) fd.append("resume", file);

      previewBadge.textContent = "Extracting...";
      try {
        const res = await fetch("/api/extract-preview", {
          method: "POST",
          headers: { "X-CSRF-Token": getCsrfToken() },
          body: fd,
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Unable to read PDF.");

        dropZone.classList.add("has-file");
        dropZoneTitle.textContent = data.filename;
        dropZoneMeta.textContent = `${data.page_count} page(s) · ${data.word_count} words extracted`;
        fileDetailsBar.classList.remove("hidden");
        fileDetailsText.textContent = `${data.filename} (${data.word_count} words)`;
        previewBadge.textContent = `${data.page_count} page(s) · ${data.word_count} words`;
        previewPane.textContent = data.preview;
      } catch (err) {
        resetFileUI();
        showToast(err.message);
      }
    };

    const loadSample = async () => {
      try {
        const res = await fetch("/api/sample-data");
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Failed to load sample data.");

        useSample = true;
        if (savedSelect) savedSelect.value = "";
        jobTitleInput.value = data.job_title;
        companyInput.value = data.company_name;
        jdInput.value = data.job_description;
        updateWords();
        await fetchPreview(true);
        showToast("Sample resume & job description loaded.");
      } catch (err) {
        showToast(err.message);
      }
    };

    resumeInput.addEventListener("change", () => {
      const file = resumeInput.files[0];
      if (file) {
        useSample = false;
        if (savedSelect) savedSelect.value = "";
        fetchPreview(false, file);
      }
    });

    savedSelect?.addEventListener("change", () => {
      if (savedSelect.value) {
        useSample = false;
        resumeInput.value = "";
        const label = savedSelect.options[savedSelect.selectedIndex].textContent;
        dropZone.classList.add("has-file");
        dropZoneTitle.textContent = "Using saved resume";
        dropZoneMeta.textContent = label;
        fileDetailsBar.classList.remove("hidden");
        fileDetailsText.textContent = label;
        previewBadge.textContent = "Saved Document";
        previewPane.textContent = `Selected saved resume: ${label}`;
      } else {
        resetFileUI();
      }
    });

    ["dragenter", "dragover"].forEach((evt) => {
      dropZone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropZone.classList.add("drag-over");
      });
    });

    ["dragleave", "drop"].forEach((evt) => {
      dropZone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropZone.classList.remove("drag-over");
      });
    });

    dropZone.addEventListener("drop", (e) => {
      const files = e.dataTransfer?.files;
      if (files && files.length > 0) {
        resumeInput.files = files;
        useSample = false;
        if (savedSelect) savedSelect.value = "";
        fetchPreview(false, files[0]);
      }
    });

    $("clearFileBtn")?.addEventListener("click", resetFileUI);
    $("loadSampleBtn")?.addEventListener("click", loadSample);
    $("resetFormBtn")?.addEventListener("click", () => {
      form.reset();
      resetFileUI();
      updateWords();
    });
    jdInput.addEventListener("input", updateWords);

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const file = resumeInput.files[0];
      const savedId = savedSelect?.value || "";
      if (!useSample && !file && !savedId) {
        showToast("Please upload a PDF resume, select a saved resume, or use the sample.");
        return;
      }
      if (jdInput.value.trim().split(/\s+/).length < 8) {
        showToast("Please paste a job description with at least 8 words.");
        return;
      }

      const fd = new FormData();
      fd.append("use_sample", String(useSample));
      if (savedId) fd.append("resume_id", savedId);
      if (!useSample && file) fd.append("resume", file);
      fd.append("job_title", jobTitleInput.value.trim() || "Target Role");
      fd.append("company_name", companyInput.value.trim());
      fd.append("job_description", jdInput.value.trim());

      setLoading(true, "Extracting document & calculating match alignment...");
      try {
        const res = await fetch("/api/analyze", {
          method: "POST",
          headers: { "X-CSRF-Token": getCsrfToken() },
          body: fd,
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Analysis failed.");
        window.location.href = `/results/${data.analysis.id}`;
      } catch (err) {
        setLoading(false);
        showToast(err.message);
      }
    });

    const params = new URLSearchParams(window.location.search);
    if (params.get("sample") === "1") {
      loadSample();
    }
    updateWords();
  }

  function initResultsPage() {
    const payloadEl = $("resultsPayload");
    if (!payloadEl || typeof Chart === "undefined") return;
    const analysis = JSON.parse(payloadEl.textContent);

    const scoreCtx = $("resultsScoreChart");
    if (scoreCtx) {
      new Chart(scoreCtx, {
        type: "doughnut",
        data: {
          labels: ["Match Score", "Remaining Gap"],
          datasets: [
            {
              data: [analysis.overall_score, Math.max(0, 100 - analysis.overall_score)],
              backgroundColor: ["#FF4500", "#292929"],
              borderWidth: 0,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "74%",
          plugins: {
            legend: { position: "bottom", labels: { color: "#D1D5DB" } },
          },
        },
      });
    }

    const kwCtx = $("resultsKeywordChart");
    if (kwCtx) {
      const keywords = (analysis.top_keywords || []).slice(0, 9);
      new Chart(kwCtx, {
        type: "bar",
        data: {
          labels: keywords.map((k) => k.term),
          datasets: [
            {
              label: "Job Posting Importance",
              data: keywords.map((k) => k.jd_weight),
              backgroundColor: "#FF4500",
              borderRadius: 4,
            },
            {
              label: "Resume Representation",
              data: keywords.map((k) => k.resume_weight),
              backgroundColor: "#FFE0E0",
              borderRadius: 4,
            },
          ],
        },
        options: {
          indexAxis: "y",
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            x: { ticks: { color: "#9CA3AF" }, grid: { color: "#292929" } },
            y: { ticks: { color: "#D1D5DB" }, grid: { color: "#1A1A1A" } },
          },
          plugins: {
            legend: { position: "bottom", labels: { color: "#D1D5DB" } },
          },
        },
      });
    }
  }

  function initHistoryPage() {
    const payloadEl = $("historyPayload");
    if (payloadEl && typeof Chart !== "undefined") {
      const analyses = JSON.parse(payloadEl.textContent);
      const ordered = [...analyses].reverse();
      const trendCtx = $("historyTrendChart");
      if (trendCtx) {
        new Chart(trendCtx, {
          type: "line",
          data: {
            labels: ordered.map((a) => `#${a.id} ${a.job_title.slice(0, 14)}`),
            datasets: [
              {
                label: "Overall Match %",
                data: ordered.map((a) => a.overall_score),
                borderColor: "#FF4500",
                backgroundColor: "rgba(255, 69, 0, 0.14)",
                fill: true,
                tension: 0.28,
              },
              {
                label: "Skill Coverage %",
                data: ordered.map((a) => a.skill_coverage),
                borderColor: "#FFE0E0",
                fill: false,
                tension: 0.28,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
              x: { ticks: { color: "#9CA3AF" }, grid: { color: "#292929" } },
              y: { min: 0, max: 100, ticks: { color: "#9CA3AF" }, grid: { color: "#292929" } },
            },
            plugins: {
              legend: { position: "bottom", labels: { color: "#D1D5DB" } },
            },
          },
        });
      }
    }

    const searchInput = $("historySearchInput");
    const minScoreSelect = $("historyMinScore");
    const countLabel = $("historyCountLabel");
    const rows = Array.from(document.querySelectorAll("#historyTableBody tr"));

    const applyFilter = () => {
      const q = (searchInput?.value || "").trim().toLowerCase();
      const minScore = Number(minScoreSelect?.value || 0);
      let visible = 0;
      rows.forEach((tr) => {
        const score = Number(tr.dataset.score || 0);
        const text = tr.dataset.search || "";
        const show = score >= minScore && (!q || text.includes(q));
        tr.classList.toggle("hidden", !show);
        if (show) visible += 1;
      });
      if (countLabel) countLabel.textContent = `${visible} record(s)`;
    };

    searchInput?.addEventListener("input", applyFilter);
    minScoreSelect?.addEventListener("change", applyFilter);

    document.querySelectorAll(".delete-history-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.id;
        try {
          const res = await fetch(`/api/analyses/${id}`, {
            method: "DELETE",
            headers: { "X-CSRF-Token": getCsrfToken() },
          });
          if (!res.ok) throw new Error("Failed to delete analysis.");
          btn.closest("tr")?.remove();
          showToast(`Removed analysis #${id}.`);
        } catch (err) {
          showToast(err.message);
        }
      });
    });
  }

  function initSkillsPage() {
    const select = $("skillsAnalysisSelect");
    select?.addEventListener("change", () => {
      window.location.href = `/skills?analysis_id=${select.value}`;
    });

    const payloadEl = $("skillsPayload");
    if (!payloadEl || typeof Chart === "undefined") return;
    const analysis = JSON.parse(payloadEl.textContent);
    const catCtx = $("skillsCategoryChart");
    if (!catCtx) return;

    const breakdown = analysis.category_breakdown || [];
    new Chart(catCtx, {
      type: "bar",
      data: {
        labels: breakdown.map((b) => b.category),
        datasets: [
          {
            label: "Required in Posting",
            data: breakdown.map((b) => b.jd_count),
            backgroundColor: "#292929",
            borderRadius: 4,
          },
          {
            label: "Matched in Resume",
            data: breakdown.map((b) => b.matched_count),
            backgroundColor: "#FF4500",
            borderRadius: 4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { ticks: { color: "#9CA3AF" }, grid: { color: "#1A1A1A" } },
          y: { beginAtZero: true, ticks: { precision: 0, color: "#9CA3AF" }, grid: { color: "#292929" } },
        },
        plugins: {
          legend: { position: "bottom", labels: { color: "#D1D5DB" } },
        },
      },
    });
  }

  function initProfileAndSettings() {
    document.querySelectorAll(".delete-resume-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.id;
        try {
          const res = await fetch(`/api/resumes/${id}`, {
            method: "DELETE",
            headers: { "X-CSRF-Token": getCsrfToken() },
          });
          if (!res.ok) throw new Error("Failed to delete resume.");
          $(`resume-row-${id}`)?.remove();
          showToast("Uploaded resume removed.");
        } catch (err) {
          showToast(err.message);
        }
      });
    });

    const settingsRoot = document.querySelector('[data-page="settings"]');
    if (!settingsRoot) return;

    const roleInput = $("prefDefaultRole");
    const formatSelect = $("prefReportFormat");
    if (roleInput) roleInput.value = localStorage.getItem("resumeiq_default_role") || "";
    if (formatSelect) formatSelect.value = localStorage.getItem("resumeiq_report_format") || "pdf";

    $("savePrefsBtn")?.addEventListener("click", () => {
      localStorage.setItem("resumeiq_default_role", (roleInput?.value || "").trim());
      localStorage.setItem("resumeiq_report_format", formatSelect?.value || "pdf");
      showToast("Preferences saved.");
    });

    $("clearAllDataBtn")?.addEventListener("click", async () => {
      try {
        const res = await fetch("/api/analyses/clear", {
          method: "DELETE",
          headers: { "X-CSRF-Token": getCsrfToken() },
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Failed to clear history.");
        const countText = $("settingsCountText");
        if (countText) countText.textContent = "0 analysis record(s)";
        showToast(`Cleared ${data.removed_count} analysis record(s).`);
      } catch (err) {
        showToast(err.message);
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initNavigation();
    initAuthForms();
    initAnalyzePage();
    initResultsPage();
    initHistoryPage();
    initSkillsPage();
    initProfileAndSettings();
  });
})();
