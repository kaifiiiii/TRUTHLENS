// Set window.TRUTHLENS_API_BASE before this script to point at a deployed backend.
const API_BASE = window.TRUTHLENS_API_BASE || "http://127.0.0.1:8000";
const API_URL_CLAIM = API_BASE + "/verify";
const API_URL_VIDEO = API_BASE + "/verify-video";

const $ = id => document.getElementById(id);
const tabs = document.querySelectorAll(".tab");
const input = $("claimInput"), verifyBtn = $("verifyBtn"), toast = $("toast"), errorBox = $("errorBox");
const scanPanel = $("scanPanel"), scanClaim = $("scanClaim"), progressFill = $("progressFill");
const historyModal = $("historyModal"), historyList = $("historyList");
const overlay = $("overlay"), resultsSection = $("results");
const singleResult = $("singleResult"), videoResults = $("videoResults");

let currentMode = "text";
const placeholders = { text: "Paste your claim or URL...", youtube: "Paste a YouTube video URL..." };

function escapeHTML(v) {
  return String(v ?? "").replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#039;");
}
function safeUrl(u) {
  try { const p = new URL(u); return (p.protocol === "http:" || p.protocol === "https:") ? p.href : null; }
  catch { return null; }
}
function linkHTML(u, label) {
  const href = safeUrl(u);
  return href ? '<a href="' + escapeHTML(href) + '" target="_blank" rel="noopener noreferrer">' + label + "</a>" : "";
}
const pct = (n, d = 0) => (Number(n || 0) * 100).toFixed(d) + "%";

function setMode(mode) {
  currentMode = mode;
  tabs.forEach(t => t.classList.toggle("active", t.dataset.mode === mode));
  input.placeholder = placeholders[mode];
}
tabs.forEach(tab => tab.addEventListener("click", () => { setMode(tab.dataset.mode); input.focus(); }));

document.querySelectorAll(".example-chip").forEach(chip => chip.addEventListener("click", () => {
  setMode("text");
  input.value = chip.getAttribute("data-claim");
  input.focus();
}));
$("viewSources").addEventListener("click", () => $("sources").scrollIntoView({ behavior: "smooth" }));

function showToast(msg) {
  toast.textContent = msg;
  toast.classList.add("show");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => toast.classList.remove("show"), 3200);
}
function showError(msg) { errorBox.textContent = "Error: " + msg; errorBox.classList.remove("hidden"); }

/* ---------- history ---------- */
function getHistory() { try { return JSON.parse(localStorage.getItem("truthlens-history") || "[]"); } catch { return []; } }
function saveHistory(value, mode, verdict) {
  try {
    const h = getHistory();
    h.unshift({ value, mode, verdict: verdict || "N/A", time: new Date().toLocaleString() });
    localStorage.setItem("truthlens-history", JSON.stringify(h.slice(0, 20)));
  } catch {}
}
function renderHistory() {
  const h = getHistory();
  historyList.innerHTML = h.length ? h.map(i =>
    '<div class="history-item"><strong>' + escapeHTML(i.value) + "</strong><small>" +
    escapeHTML(i.mode) + " &middot; " + escapeHTML(i.verdict) + " &middot; " + escapeHTML(i.time) + "</small></div>").join("")
    : '<div class="empty-history">No verification history yet.</div>';
}

/* ---------- dialogs (focus + Escape) ---------- */
let lastFocus = null;
function openHistory() {
  lastFocus = document.activeElement; renderHistory();
  historyModal.classList.add("open"); historyModal.setAttribute("aria-hidden", "false");
  $("modalClose").focus();
}
function closeHistory() {
  if (!historyModal.classList.contains("open")) return;
  historyModal.classList.remove("open"); historyModal.setAttribute("aria-hidden", "true");
  lastFocus && lastFocus.focus();
}
function openDrawer() {
  lastFocus = document.activeElement;
  resultsSection.classList.add("open"); overlay.classList.add("open");
  resultsSection.setAttribute("aria-hidden", "false"); $("closeResults").focus();
}
function closeDrawer() {
  if (!resultsSection.classList.contains("open")) return;
  resultsSection.classList.remove("open"); overlay.classList.remove("open");
  resultsSection.setAttribute("aria-hidden", "true"); lastFocus && lastFocus.focus();
}
$("historyBtn").addEventListener("click", openHistory);
$("modalClose").addEventListener("click", closeHistory);
$("modalBackdrop").addEventListener("click", closeHistory);
$("clearHistory").addEventListener("click", () => { localStorage.removeItem("truthlens-history"); renderHistory(); showToast("History cleared."); });
$("closeResults").addEventListener("click", closeDrawer);
overlay.addEventListener("click", closeDrawer);
document.addEventListener("keydown", e => { if (e.key === "Escape") { closeHistory(); closeDrawer(); } });

/* ---------- scan animation ---------- */
let scanTimers = [];
const stepIds = ["step1", "step2", "step3", "step4"];
function setStep(id, text, done) {
  const li = $(id);
  li.classList.toggle("done", done);
  li.querySelector(".step-icon").textContent = done ? "\u2713" : "\u25CB";
  if (text) li.lastChild.textContent = " " + text;
}
function startScan(label, stepLabels) {
  scanClaim.textContent = "\u201C" + label + "\u201D";
  progressFill.style.width = "0%";
  stepIds.forEach((id, i) => setStep(id, stepLabels[i], false));
  [20, 50, 75, 92].forEach((w, i) => scanTimers.push(setTimeout(() => { setStep(stepIds[i], null, true); progressFill.style.width = w + "%"; }, (i + 1) * 900)));
  scanTimers.push(setTimeout(() => setStep("step4", "Almost there, still working...", true), 7000));
}
function stopScan() {
  scanTimers.forEach(clearTimeout); scanTimers = [];
  progressFill.style.width = "100%";
  stepIds.forEach(id => setStep(id, null, true));
}

/* ---------- verify ---------- */
async function verify() {
  const value = input.value.trim();
  if (!value) { showToast("Please enter something to verify."); input.focus(); return; }
  if (verifyBtn.disabled) return;

  errorBox.classList.add("hidden");
  closeDrawer();
  scanPanel.classList.remove("hidden");
  verifyBtn.disabled = true;
  startScan(value, currentMode === "text"
    ? ["Classifier analysis", "Evidence search", "Source cross-check", "Generating explanation"]
    : ["Fetching transcript", "Extracting claims", "Checking evidence", "Generating explanations"]);

  try {
    let response;
    try {
      response = await fetch(currentMode === "text" ? API_URL_CLAIM : API_URL_VIDEO, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(currentMode === "text" ? { claim: value } : { url: value })
      });
    } catch { throw new Error("Can't reach the verification server. Make sure the backend is running."); }

    if (!response.ok) {
      let detail = "Server error (" + response.status + ").";
      try { const d = await response.json(); if (d && d.detail) detail = typeof d.detail === "string" ? d.detail : JSON.stringify(d.detail); } catch {}
      throw new Error(detail);
    }
    const data = await response.json();
    stopScan();
    setTimeout(() => {
      scanPanel.classList.add("hidden");
      if (currentMode === "text") {
        singleResult.classList.remove("hidden"); videoResults.classList.add("hidden");
        displayResults(data); saveHistory(value, currentMode, data.grounded_verdict);
      } else {
        singleResult.classList.add("hidden"); videoResults.classList.remove("hidden");
        displayVideoResults(data); saveHistory(value, currentMode, data.claims_found + " claims");
      }
      openDrawer();
    }, 400);
  } catch (err) {
    stopScan(); scanPanel.classList.add("hidden"); showError(err.message);
  } finally { verifyBtn.disabled = false; }
}
verifyBtn.addEventListener("click", verify);
input.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); verify(); }
});

document.querySelectorAll(".tab2-btn").forEach(btn => btn.addEventListener("click", () => {
  document.querySelectorAll(".tab2-btn").forEach(b => b.classList.remove("active"));
  document.querySelectorAll(".tab-content").forEach(c => c.classList.add("hidden"));
  btn.classList.add("active");
  $("tab-" + btn.getAttribute("data-tab")).classList.remove("hidden");
}));

/* ---------- rendering ---------- */
const verdictClass = v => ({ "Supported": "v-supported", "Contradicted": "v-contradicted", "Conflicting Evidence": "v-conflicting" }[v] || "v-insufficient");
const badgeClass = v => ({ "Supported": "badge-supported", "Contradicted": "badge-contradicted", "Conflicting Evidence": "badge-conflicting", "Error": "badge-error" }[v] || "badge-insufficient");
const verdictIconChar = v => ({ "Supported": "\u2713", "Contradicted": "\u2715", "Conflicting Evidence": "!" }[v] || "?");

function displayResults(data) {
  const verdict = data.grounded_verdict || "Insufficient Evidence";
  const evidence = Array.isArray(data.evidence) ? data.evidence : [];
  document.querySelector("#singleResult .result-header").className = "result-header " + verdictClass(verdict);
  $("verdictIcon").textContent = verdictIconChar(verdict);
  $("groundedVerdict").textContent = verdict.toUpperCase();
  $("mlConfidenceLine").textContent = pct(data.ml_confidence) + " classifier confidence";
  $("resultClaim").textContent = "\u201C" + (data.claim || "") + "\u201D";
  $("mlVerdict").textContent = data.ml_verdict || "N/A";
  $("mlConfidenceSmall").textContent = pct(data.ml_confidence, 1);
  $("evidenceCount").textContent = evidence.length + " sources";
  $("explanation").textContent = data.explanation || "";

  const evDiv = $("evidenceList"), srcDiv = $("sourcesList");
  evDiv.innerHTML = ""; srcDiv.innerHTML = "";
  if (!data.has_relevant_evidence || !evidence.length) {
    evDiv.innerHTML = '<p class="empty-note">No relevant evidence found.</p>';
    srcDiv.innerHTML = '<p class="empty-note">No sources to show.</p>';
    return;
  }
  evidence.forEach(ev => {
    const bad = data.contradicting_sources && data.contradicting_sources.indexOf(ev.source) !== -1;
    const tag = ev.source_type === "live_search" ? " &middot; live web" : "";
    const item = document.createElement("div");
    item.className = "evidence-item";
    item.innerHTML =
      '<div class="evidence-icon ' + (bad ? "bad" : "ok") + '">' + (bad ? "\u2715" : "\u2713") + "</div>" +
      '<div class="evidence-body"><strong>' + escapeHTML(ev.title) + "</strong>" +
      '<div class="evidence-meta">' + escapeHTML(ev.source) + " &middot; " + escapeHTML(ev.date) + tag + "</div>" +
      "<p>" + escapeHTML(ev.content) + "</p>" + linkHTML(ev.url, "Read source &rarr;") + "</div>";
    evDiv.appendChild(item);

    const s = document.createElement("div");
    s.className = "evidence-item";
    s.innerHTML = '<div class="evidence-body"><strong>' + escapeHTML(ev.source) + "</strong>" +
      '<div class="evidence-meta">' + escapeHTML(ev.title) + "</div>" + linkHTML(ev.url, escapeHTML(ev.url)) + "</div>";
    srcDiv.appendChild(s);
  });
}

function displayVideoResults(data) {
  $("videoSummary").textContent = data.claims_found + " claims found, " + data.transcript_char_count + " characters of transcript analyzed";
  const list = $("claimCardsList");
  list.innerHTML = "";
  if (!data.claims_found || !Array.isArray(data.results)) {
    list.innerHTML = '<p class="empty-note">No checkable factual claims were found in this video.</p>';
    return;
  }
  data.results.forEach(r => {
    const card = document.createElement("div");
    card.className = "claim-card";
    card.tabIndex = 0;
    const ev = (r.evidence || []).map(e =>
      '<div class="claim-card-meta"><strong>' + escapeHTML(e.source) + (e.source_type === "live_search" ? " (live web)" : " (curated)") +
      ":</strong> " + escapeHTML(e.title) + "</div>").join("") || '<div class="claim-card-meta">No evidence found.</div>';
    card.innerHTML =
      '<div class="claim-card-top"><p class="claim-card-text">' + escapeHTML(r.claim) + "</p>" +
      '<span class="claim-card-badge ' + badgeClass(r.grounded_verdict) + '">' + escapeHTML(r.grounded_verdict) + "</span></div>" +
      '<div class="claim-card-detail"><p>' + escapeHTML(r.explanation) + "</p>" +
      '<div class="claim-card-meta">ML classifier: ' + escapeHTML(r.ml_verdict) + " (" + pct(r.ml_confidence) + ") &middot; " +
      escapeHTML(r.curated_count) + " curated + " + escapeHTML(r.live_count) + " live sources</div>" + ev + "</div>";
    const toggle = () => card.classList.toggle("expanded");
    card.addEventListener("click", toggle);
    card.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } });
    list.appendChild(card);
  });
}