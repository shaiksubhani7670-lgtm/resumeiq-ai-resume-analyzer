const state = {
  currentAnalysis: null,
  history: [],
  taxonomy: {},
  useSample: false,
  charts: {
    scoreDoughnut: null,
    categoryBar: null,
    keywords: null,
    historyTrend: null,
  },
};

const els = {
  mobileMenuBtn: document.getElementById("mobileMenuBtn"),
  mobileNavDrawer: document.getElementById("mobileNavDrawer"),
  historyBadge: document.getElementById("historyBadge"),
  quickNewBtn: document.getElementById("quickNewBtn"),
  heroStartBtn: document.getElementById("heroStartBtn"),
  analyzeForm: document.getElementById("analyzeForm"),
  dropZone: document.getElementById("dropZone"),
  dropZoneTitle: document.getElementById("dropZoneTitle"),
  dropZoneMeta: document.getElementById("dropZoneMeta"),
  resumeInput: document.getElementById("resumeInput"),
  sampleBanner: document.getElementById("sampleBanner"),
  loadSampleBtn: document.getElementById("loadSampleBtn"),
  clearSampleBtn: document.getElementById("clearSampleBtn"),
  jobTitleInput: document.getElementById("jobTitleInput"),
  companyInput: document.getElementById("companyInput"),
  jdInput: document.getElementById("jdInput"),
  jdWordCounter: document.getElementById("jdWordCounter"),
  resetFormBtn: document.getElementById("resetFormBtn"),
  recentPreviewList: document.getElementById("recentPreviewList"),
  dashboardEmpty: document.getElementById("dashboardEmpty"),
  dashboardContent: document.getElementById("dashboardContent"),
  emptyToAnalyzeBtn: document.getElementById("emptyToAnalyzeBtn"),
  dashId: document.getElementById("dashId"),
  dashJobTitle: document.getElementById("dashJobTitle"),
  dashMeta: document.getElementById("dashMeta"),
  downloadPdfBtn: document.getElementById("downloadPdfBtn"),
  downloadMdBtn: document.getElementById("downloadMdBtn"),
  kpiOverall: document.getElementById("kpiOverall"),
  kpiVerdict: document.getElementById("kpiVerdict"),
  kpiSkillRate: document.getElementById("kpiSkillRate"),
  kpiSkillCounts: document.getElementById("kpiSkillCounts"),
  kpiTfidf: document.getElementById("kpiTfidf"),
  kpiWords: document.getElementById("kpiWords"),
  kpiPages: document.getElementById("kpiPages"),
  matchingCountPill: document.getElementById("matchingCountPill"),
  missingCountPill: document.getElementById("missingCountPill"),
  extractedCountPill: document.getElementById("extractedCountPill"),
  matchingSkillsContainer: document.getElementById("matchingSkillsContainer"),
  missingSkillsContainer: document.getElementById("missingSkillsContainer"),
  extractedSkillsContainer: document.getElementById("extractedSkillsContainer"),
  suggestionsContainer: document.getElementById("suggestionsContainer"),
  resumePreviewBox: document.getElementById("resumePreviewBox"),
  historyEmpty: document.getElementById("historyEmpty"),
  historyTableWrap: document.getElementById("historyTableWrap"),
  historyTableBody: document.getElementById("historyTableBody"),
  taxonomyContainer: document.getElementById("taxonomyContainer"),
  taxonomySearch: document.getElementById("taxonomySearch"),
  loadingOverlay: document.getElementById("loadingOverlay"),
  toastContainer: document.getElementById("toastContainer"),
};

function showToast(message, type = "info") {
  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  els.toastContainer.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

function setLoading(visible) {
  els.loadingOverlay.classList.toggle("hidden", !visible);
}

function scrollToSection(sectionId) {
  const target = document.getElementById(sectionId);
  if (target) {
    target.scrollIntoView({ behavior: "smooth", block: "start" });
  }
  els.mobileNavDrawer.classList.add("hidden");
}

function updateWordCounter() {
  const text = els.jdInput.value.trim();
  const words = text ? text.split(/\s+/).length : 0;
  els.jdWordCounter.textContent = `${words} word${words === 1 ? "" : "s"}`;
}

function setSelectedFileUI(file) {
  if (file) {
    state.useSample = false;
    els.sampleBanner.classList.add("hidden");
    els.dropZone.classList.add("has-file");
    els.dropZoneTitle.textContent = file.name;
    const sizeKb = (file.size / 1024).toFixed(1);
    els.dropZoneMeta.textContent = `${sizeKb} KB — Ready for PyMuPDF extraction`;
  } else {
    els.dropZone.classList.remove("has-file");
    els.dropZoneTitle.textContent = "Drag & drop your PDF resume here";
    els.dropZoneMeta.textContent = "or click to browse from your computer (.pdf, max 5 MB)";
  }
}

function destroyChart(key) {
  if (state.charts[key]) {
    state.charts[key].destroy();
    state.charts[key] = null;
  }
}

function getScoreVerdict(score) {
  if (score >= 75) return "Strong Match";
  if (score >= 55) return "Moderate Fit — Tune Keywords";
  return "Needs Targeted Skill Updates";
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderSkillChips(container, skills, chipClass, emptyText) {
  container.innerHTML = "";
  if (!skills || skills.length === 0) {
    const empty = document.createElement("div");
    empty.className = "text-xs text-zinc-500 py-2";
    empty.textContent = emptyText;
    container.appendChild(empty);
    return;
  }
  skills.forEach((skill) => {
    const chip = document.createElement("span");
    chip.className = `skill-chip ${chipClass}`;
    chip.innerHTML = `${escapeHtml(skill.name)} <small>${escapeHtml(skill.category)}</small>`;
    container.appendChild(chip);
  });
}

function darkChartDefaults() {
  return {
    tickColor: "#a1a1aa",
    gridColor: "rgba(255, 255, 255, 0.08)",
    legendColor: "#e4e4e7",
  };
}

function renderDashboard(analysis) {
  state.currentAnalysis = analysis;
  if (!analysis) {
    els.dashboardEmpty.classList.remove("hidden");
    els.dashboardContent.classList.add("hidden");
    return;
  }

  els.dashboardEmpty.classList.add("hidden");
  els.dashboardContent.classList.remove("hidden");

  els.dashId.textContent = analysis.id;
  els.dashJobTitle.textContent = analysis.company_name
    ? `${analysis.job_title} — ${analysis.company_name}`
    : analysis.job_title;
  els.dashMeta.textContent = `Resume: ${analysis.resume_filename} | Analyzed: ${analysis.created_at}`;

  els.kpiOverall.textContent = `${analysis.overall_score}%`;
  els.kpiVerdict.textContent = getScoreVerdict(analysis.overall_score);
  els.kpiSkillRate.textContent = `${analysis.skill_match_rate}%`;
  els.kpiSkillCounts.textContent = `${analysis.matching_skills.length} of ${analysis.jd_skills.length} JD skills matched`;
  els.kpiTfidf.textContent = `${analysis.tfidf_similarity}%`;
  els.kpiWords.textContent = analysis.resume_word_count;
  els.kpiPages.textContent = `words across ${analysis.resume_page_count} page(s)`;

  els.matchingCountPill.textContent = analysis.matching_skills.length;
  els.missingCountPill.textContent = analysis.missing_skills.length;
  els.extractedCountPill.textContent = analysis.resume_skills.length;

  renderSkillChips(
    els.matchingSkillsContainer,
    analysis.matching_skills,
    "chip-match",
    "No matching canonical skills detected yet."
  );
  renderSkillChips(
    els.missingSkillsContainer,
    analysis.missing_skills,
    "chip-missing",
    "Great — no required taxonomy skills are missing."
  );
  renderSkillChips(
    els.extractedSkillsContainer,
    analysis.resume_skills,
    "chip-neutral",
    "No taxonomy skills extracted from resume."
  );

  els.suggestionsContainer.innerHTML = "";
  analysis.suggestions.forEach((item) => {
    const priorityClass =
      item.priority === "High"
        ? "pill-danger"
        : item.priority === "Medium"
        ? "pill-warning"
        : "pill-neutral";
    const card = document.createElement("div");
    card.className = "suggestion-card";
    card.innerHTML = `
      <div class="flex items-center gap-2 mb-1.5">
        <span class="pill ${priorityClass}">${escapeHtml(item.priority)}</span>
        <span class="font-semibold text-sm text-white">${escapeHtml(item.title)}</span>
      </div>
      <div class="text-xs text-zinc-400 leading-relaxed">${escapeHtml(item.detail)}</div>
    `;
    els.suggestionsContainer.appendChild(card);
  });

  els.resumePreviewBox.textContent = analysis.resume_preview || "";

  renderDashboardCharts(analysis);
}

function renderDashboardCharts(analysis) {
  if (typeof Chart === "undefined") return;
  const theme = darkChartDefaults();

  destroyChart("scoreDoughnut");
  const scoreCtx = document.getElementById("scoreDoughnutChart");
  const remaining = Math.max(0, 100 - analysis.overall_score);
  state.charts.scoreDoughnut = new Chart(scoreCtx, {
    type: "doughnut",
    data: {
      labels: ["Overall Match", "Gap Remaining"],
      datasets: [
        {
          data: [analysis.overall_score, remaining],
          backgroundColor: ["#ef233c", "#27272a"],
          borderWidth: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "72%",
      plugins: {
        legend: { position: "bottom", labels: { color: theme.legendColor } },
      },
    },
  });

  destroyChart("categoryBar");
  const catCtx = document.getElementById("categoryBarChart");
  const breakdown = analysis.category_breakdown || [];
  state.charts.categoryBar = new Chart(catCtx, {
    type: "bar",
    data: {
      labels: breakdown.map((b) => b.category),
      datasets: [
        {
          label: "JD Required",
          data: breakdown.map((b) => b.jd_count),
          backgroundColor: "#3f3f46",
          borderRadius: 6,
        },
        {
          label: "Matched in Resume",
          data: breakdown.map((b) => b.matched_count),
          backgroundColor: "#ef233c",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: theme.tickColor }, grid: { color: theme.gridColor } },
        y: { beginAtZero: true, ticks: { precision: 0, color: theme.tickColor }, grid: { color: theme.gridColor } },
      },
      plugins: {
        legend: { position: "bottom", labels: { color: theme.legendColor } },
      },
    },
  });

  destroyChart("keywords");
  const kwCtx = document.getElementById("keywordChart");
  const keywords = (analysis.top_keywords || []).slice(0, 10);
  state.charts.keywords = new Chart(kwCtx, {
    type: "bar",
    data: {
      labels: keywords.map((k) => k.term),
      datasets: [
        {
          label: "Job Description TF-IDF Weight",
          data: keywords.map((k) => k.jd_weight),
          backgroundColor: "#ef233c",
          borderRadius: 4,
        },
        {
          label: "Resume TF-IDF Weight",
          data: keywords.map((k) => k.resume_weight),
          backgroundColor: "#10b981",
          borderRadius: 4,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: theme.tickColor }, grid: { color: theme.gridColor } },
        y: { ticks: { color: theme.tickColor }, grid: { color: theme.gridColor } },
      },
      plugins: {
        legend: { position: "bottom", labels: { color: theme.legendColor } },
      },
    },
  });
}

function renderHistoryTrendChart() {
  if (typeof Chart === "undefined") return;
  const theme = darkChartDefaults();
  destroyChart("historyTrend");
  const ctx = document.getElementById("historyTrendChart");
  const ordered = [...state.history].reverse();

  state.charts.historyTrend = new Chart(ctx, {
    type: "line",
    data: {
      labels: ordered.map((item) => `#${item.id} ${item.job_title.slice(0, 16)}`),
      datasets: [
        {
          label: "Overall Match %",
          data: ordered.map((item) => item.overall_score),
          borderColor: "#ef233c",
          backgroundColor: "rgba(239, 35, 60, 0.14)",
          fill: true,
          tension: 0.3,
        },
        {
          label: "Skill Match %",
          data: ordered.map((item) => item.skill_match_rate),
          borderColor: "#10b981",
          fill: false,
          tension: 0.3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { ticks: { color: theme.tickColor }, grid: { color: theme.gridColor } },
        y: { min: 0, max: 100, ticks: { color: theme.tickColor }, grid: { color: theme.gridColor } },
      },
      plugins: {
        legend: { position: "bottom", labels: { color: theme.legendColor } },
      },
    },
  });
}

function renderHistory() {
  els.historyBadge.textContent = state.history.length;

  els.recentPreviewList.innerHTML = "";
  if (state.history.length === 0) {
    els.recentPreviewList.innerHTML =
      '<div class="text-sm text-zinc-500 py-3">No analyses saved yet. Run your first comparison!</div>';
  } else {
    state.history.slice(0, 4).forEach((item) => {
      const div = document.createElement("div");
      div.className = "recent-item";
      div.innerHTML = `
        <div>
          <div class="font-semibold text-sm text-white">${escapeHtml(item.job_title)}</div>
          <div class="text-xs text-zinc-500">${escapeHtml(item.resume_filename)} &middot; ${escapeHtml(item.created_at)}</div>
        </div>
        <span class="pill ${item.overall_score >= 70 ? "pill-success" : "pill-danger"}">${item.overall_score}%</span>
      `;
      div.addEventListener("click", () => {
        renderDashboard(item);
        scrollToSection("dashboard");
      });
      els.recentPreviewList.appendChild(div);
    });
  }

  if (state.history.length === 0) {
    els.historyEmpty.classList.remove("hidden");
    els.historyTableWrap.classList.add("hidden");
    renderHistoryTrendChart();
    return;
  }

  els.historyEmpty.classList.add("hidden");
  els.historyTableWrap.classList.remove("hidden");
  els.historyTableBody.innerHTML = "";

  state.history.forEach((item) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>
        <strong class="text-white">${escapeHtml(item.job_title)}</strong>
        ${item.company_name ? `<div class="text-xs text-zinc-500">${escapeHtml(item.company_name)}</div>` : ""}
      </td>
      <td class="text-zinc-300">${escapeHtml(item.resume_filename)}</td>
      <td><strong class="text-[#ef233c]">${item.overall_score}%</strong></td>
      <td class="text-zinc-300">${item.skill_match_rate}%</td>
      <td class="text-zinc-300">${item.tfidf_similarity}%</td>
      <td class="text-zinc-400">${escapeHtml(item.created_at)}</td>
      <td>
        <div class="flex gap-2">
          <button class="px-3 py-1 rounded-full bg-white/5 hover:bg-white/10 border border-white/15 text-xs font-semibold text-white open-btn" type="button">Open</button>
          <button class="px-3 py-1 rounded-full bg-[#ef233c]/10 hover:bg-[#ef233c]/25 border border-[#ef233c]/35 text-xs font-semibold text-[#fda4af] delete-btn" type="button">Delete</button>
        </div>
      </td>
    `;
    tr.querySelector(".open-btn").addEventListener("click", () => {
      renderDashboard(item);
      scrollToSection("dashboard");
    });
    tr.querySelector(".delete-btn").addEventListener("click", () => deleteAnalysisRecord(item.id));
    els.historyTableBody.appendChild(tr);
  });

  renderHistoryTrendChart();
}

function renderTaxonomy(filterText = "") {
  const query = filterText.trim().toLowerCase();
  els.taxonomyContainer.innerHTML = "";

  Object.entries(state.taxonomy).forEach(([category, skills]) => {
    const filtered = query
      ? skills.filter((s) => s.toLowerCase().includes(query) || category.toLowerCase().includes(query))
      : skills;
    if (filtered.length === 0) return;

    const group = document.createElement("div");
    group.className = "taxonomy-group";
    group.innerHTML = `<h4 class="text-sm font-semibold text-white mb-3">${escapeHtml(category)} <span class="text-zinc-500">(${filtered.length})</span></h4>`;
    const wrap = document.createElement("div");
    wrap.className = "flex flex-wrap gap-2";
    filtered.forEach((skill) => {
      const chip = document.createElement("span");
      chip.className = "skill-chip chip-neutral";
      chip.textContent = skill;
      wrap.appendChild(chip);
    });
    group.appendChild(wrap);
    els.taxonomyContainer.appendChild(group);
  });
}

async function fetchHistory() {
  const res = await fetch("/api/history");
  const data = await res.json();
  state.history = data.analyses || [];
  renderHistory();
}

async function fetchTaxonomy() {
  const res = await fetch("/api/taxonomy");
  const data = await res.json();
  state.taxonomy = data.categories || {};
  renderTaxonomy();
}

async function deleteAnalysisRecord(id) {
  try {
    const res = await fetch(`/api/analyses/${id}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Failed to delete record.");
    if (state.currentAnalysis && state.currentAnalysis.id === id) {
      renderDashboard(null);
    }
    await fetchHistory();
    showToast("Analysis deleted from history.", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function loadSampleData() {
  try {
    const res = await fetch("/api/sample-data");
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Unable to load sample data.");

    state.useSample = true;
    els.resumeInput.value = "";
    els.dropZone.classList.add("has-file");
    els.dropZoneTitle.textContent = data.resume_filename;
    els.dropZoneMeta.textContent = "Bundled sample PDF ready";
    els.sampleBanner.classList.remove("hidden");
    els.jobTitleInput.value = data.job_title;
    els.companyInput.value = data.company_name;
    els.jdInput.value = data.job_description;
    updateWordCounter();
    showToast("Sample resume and job description loaded.", "info");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleAnalyzeSubmit(event) {
  event.preventDefault();

  const file = els.resumeInput.files[0];
  if (!state.useSample && !file) {
    showToast("Please upload a PDF resume or click 'Use Sample Resume & JD'.", "error");
    return;
  }
  const jdText = els.jdInput.value.trim();
  if (jdText.split(/\s+/).length < 8) {
    showToast("Please paste a job description with at least 8 words.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("use_sample", String(state.useSample));
  if (!state.useSample && file) {
    formData.append("resume", file);
  }
  formData.append("job_title", els.jobTitleInput.value.trim() || "Target Role");
  formData.append("company_name", els.companyInput.value.trim());
  formData.append("job_description", jdText);

  setLoading(true);
  try {
    const res = await fetch("/api/analyze", { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Analysis failed.");

    await fetchHistory();
    renderDashboard(data.analysis);
    scrollToSection("dashboard");
    showToast(`Analysis complete — ${data.analysis.overall_score}% match!`, "success");
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    setLoading(false);
  }
}

function initEvents() {
  els.mobileMenuBtn.addEventListener("click", () => {
    els.mobileNavDrawer.classList.toggle("hidden");
  });

  document.querySelectorAll(".mobile-nav-link").forEach((link) => {
    link.addEventListener("click", () => els.mobileNavDrawer.classList.add("hidden"));
  });

  els.quickNewBtn.addEventListener("click", () => scrollToSection("analyzer"));
  els.heroStartBtn.addEventListener("click", () => scrollToSection("analyzer"));
  els.emptyToAnalyzeBtn.addEventListener("click", () => scrollToSection("analyzer"));

  els.resumeInput.addEventListener("change", () => {
    setSelectedFileUI(els.resumeInput.files[0]);
  });

  ["dragenter", "dragover"].forEach((evtName) => {
    els.dropZone.addEventListener(evtName, (e) => {
      e.preventDefault();
      els.dropZone.classList.add("drag-over");
    });
  });

  ["dragleave", "drop"].forEach((evtName) => {
    els.dropZone.addEventListener(evtName, (e) => {
      e.preventDefault();
      els.dropZone.classList.remove("drag-over");
    });
  });

  els.dropZone.addEventListener("drop", (e) => {
    const files = e.dataTransfer?.files;
    if (files && files.length > 0) {
      els.resumeInput.files = files;
      setSelectedFileUI(files[0]);
    }
  });

  els.loadSampleBtn.addEventListener("click", loadSampleData);
  els.clearSampleBtn.addEventListener("click", () => {
    state.useSample = false;
    els.sampleBanner.classList.add("hidden");
    setSelectedFileUI(null);
  });

  els.resetFormBtn.addEventListener("click", () => {
    els.analyzeForm.reset();
    state.useSample = false;
    els.sampleBanner.classList.add("hidden");
    setSelectedFileUI(null);
    updateWordCounter();
  });

  els.jdInput.addEventListener("input", updateWordCounter);
  els.analyzeForm.addEventListener("submit", handleAnalyzeSubmit);

  els.downloadPdfBtn.addEventListener("click", () => {
    if (!state.currentAnalysis) return;
    window.location.href = `/api/analyses/${state.currentAnalysis.id}/report?format=pdf`;
  });

  els.downloadMdBtn.addEventListener("click", () => {
    if (!state.currentAnalysis) return;
    window.location.href = `/api/analyses/${state.currentAnalysis.id}/report?format=md`;
  });

  els.taxonomySearch.addEventListener("input", (e) => renderTaxonomy(e.target.value));
}

async function bootstrap() {
  initEvents();
  updateWordCounter();
  await Promise.all([fetchHistory(), fetchTaxonomy()]);
  if (state.history.length > 0) {
    renderDashboard(state.history[0]);
  }
}

bootstrap();
