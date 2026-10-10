const API_BASE = (location.port === "5500") ? "http://127.0.0.1:8000" : "";
const API_URL_CLAIM = API_BASE + "/verify";
const API_URL_VIDEO = API_BASE + "/verify-video";
const modeBtns = document.querySelectorAll(".mode-btn");
const input = document.getElementById("claimInput");
const inputIcon = document.getElementById("inputIcon");
const verifyBtn = document.getElementById("verifyBtn");
const errorBox = document.getElementById("errorBox");
const noticeBox = document.getElementById("noticeBox");
const scanPanel = document.getElementById("scanPanel");
const scanClaim = document.getElementById("scanClaim");
const progressFill = document.getElementById("progressFill");
const overlay = document.getElementById("overlay");
const resultsSection = document.getElementById("results");
const closeResultsBtn = document.getElementById("closeResults");
const singleResult = document.getElementById("singleResult");
const videoResults = document.getElementById("videoResults");

let currentMode = "text";

const placeholders = { text: "Paste your claim or URL...", youtube: "Paste a YouTube video URL..." };
const icons = { text: "\u{1F517}", youtube: "\u{1F517}" };

modeBtns.forEach(btn => {
  btn.addEventListener("click", () => {
    modeBtns.forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    currentMode = btn.dataset.mode;
    input.placeholder = placeholders[currentMode];
    inputIcon.textContent = icons[currentMode];
    input.value = "";
    input.focus();
  });
});

document.querySelectorAll(".example-chip").forEach(chip => {
  chip.addEventListener("click", () => {
    modeBtns.forEach(b => b.classList.toggle("active", b.dataset.mode === "text"));
    currentMode = "text";
    input.placeholder = placeholders.text;
    inputIcon.textContent = icons.text;
    input.value = chip.getAttribute("data-claim");
    input.focus();
  });
});

const historyModal = document.getElementById("historyModal");
const historyList = document.getElementById("historyList");
const closeHistory = document.getElementById("closeHistory");
const clearHistoryBtn = document.getElementById("clearHistoryBtn");

function getHistory() {
  try { return JSON.parse(localStorage.getItem("truthlens-history") || "[]"); }
  catch { return []; }
}

function saveToHistory(value, mode, verdict) {
  const history = getHistory();
  history.unshift({ value, mode, verdict: verdict || "N/A", time: new Date().toLocaleString() });
  localStorage.setItem("truthlens-history", JSON.stringify(history.slice(0, 20)));
}

function escapeHTML(value) {
  return value.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/\x27/g,"&#039;");
}

function renderHistory() {
  const history = getHistory();
  if (!history.length) { historyList.innerHTML = "<div class=\"empty-history\">No verification history yet.</div>"; return; }
  historyList.innerHTML = history.map(item =>
    "<div class=\"history-item\"><strong>" + escapeHTML(item.value) + "</strong><small>" +
    escapeHTML(item.mode) + " &middot; " + escapeHTML(item.verdict) + " &middot; " + escapeHTML(item.time) +
    "</small></div>"
  ).join("");
}

document.getElementById("historyBtn").addEventListener("click", () => {
  renderHistory();
  historyModal.classList.remove("hidden");
});
closeHistory.addEventListener("click", () => historyModal.classList.add("hidden"));
historyModal.addEventListener("click", (e) => { if (e.target === historyModal) historyModal.classList.add("hidden"); });
clearHistoryBtn.addEventListener("click", () => {
  localStorage.removeItem("truthlens-history");
  renderHistory();
});

function showError(message) {
  errorBox.textContent = "Error: " + message;
  errorBox.classList.remove("hidden");
}

function showNotice(message) {
  noticeBox.textContent = message;
  noticeBox.classList.remove("hidden");
}

function openDrawer() { resultsSection.classList.add("open"); overlay.classList.add("open"); }
function closeDrawer() { resultsSection.classList.remove("open"); overlay.classList.remove("open"); }
closeResultsBtn.addEventListener("click", closeDrawer);
overlay.addEventListener("click", closeDrawer);

let scanTimers = [];
function startScan(labelText, stepLabels) {
  scanClaim.textContent = "\"" + labelText + "\"";
  progressFill.style.width = "0%";
  const stepIds = ["step1","step2","step3","step4"];
  stepIds.forEach((id,i) => {
    const li = document.getElementById(id);
    li.classList.remove("done");
    li.querySelector(".step-icon").textContent = String.fromCharCode(9675);
    if (stepLabels) li.childNodes[li.childNodes.length-1].textContent = " " + stepLabels[i];
  });
  const progressAt = [20,50,75,92];
  stepIds.forEach((id,i) => {
    const t = setTimeout(() => {
      const li = document.getElementById(id);
      li.classList.add("done");
      li.querySelector(".step-icon").textContent = String.fromCharCode(10003);
      progressFill.style.width = progressAt[i] + "%";
    }, (i+1)*900);
    scanTimers.push(t);
  });
}
function stopScan() {
  scanTimers.forEach(t => clearTimeout(t));
  scanTimers = [];
  progressFill.style.width = "100%";
  ["step1","step2","step3","step4"].forEach(id => {
    const li = document.getElementById(id);
    li.classList.add("done");
    li.querySelector(".step-icon").textContent = String.fromCharCode(10003);
  });
}

verifyBtn.addEventListener("click", verify);
input.addEventListener("keydown", e => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) verify(); });

function looksLikeUrl(text) {
  return /^(https?:\/\/|www\.)/i.test(text.trim());
}

function detectUnsupportedPlatform(url) {
  const lower = url.toLowerCase();
  if (lower.includes("instagram.com")) return "Instagram";
  if (lower.includes("facebook.com") || lower.includes("fb.watch")) return "Facebook";
  if (lower.includes("twitter.com") || lower.includes("x.com")) return "X (Twitter)";
  if (lower.includes("t.me") || lower.includes("telegram.me")) return "Telegram";
  return null;
}

async function verify() {
  const value = input.value.trim();
  if (!value) { showError(currentMode === "text" ? "Please enter a claim before verifying." : "Please paste a YouTube URL before verifying."); return; }

  if (looksLikeUrl(value)) {
    const platform = detectUnsupportedPlatform(value);
    if (platform) {
      showNotice(platform + " content can\x27t be verified here. " + platform + "\x27s terms of service do not permit automated access to its content, so TruthLens does not support it. YouTube is supported because it provides an official way to read video captions.");
      return;
    }
    if (currentMode === "text") {
      showNotice("Text Claim mode checks written statements, not links. If this is a YouTube video, switch to YouTube mode above. For anything else, type out the claim in your own words instead.");
      return;
    }
  }

  errorBox.classList.add("hidden");
  noticeBox.classList.add("hidden");
  closeDrawer();
  scanPanel.classList.remove("hidden");
  verifyBtn.disabled = true;

  if (currentMode === "text") startScan(value, ["Classifier analysis","Evidence search","Source cross-check","Generating explanation"]);
  else startScan(value, ["Fetching transcript","Extracting claims","Checking evidence","Generating explanations"]);

  try {
    const apiUrl = currentMode === "text" ? API_URL_CLAIM : API_URL_VIDEO;
    const body = currentMode === "text" ? { claim: value } : { url: value };
    const response = await fetch(apiUrl, { method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify(body) });

    if (!response.ok) { const err = await response.json(); throw new Error(err.detail || "Something went wrong."); }
    const data = await response.json();
    stopScan();

    setTimeout(() => {
      scanPanel.classList.add("hidden");
      if (currentMode === "text") {
        singleResult.classList.remove("hidden"); videoResults.classList.add("hidden");
        displayResults(data);
        saveToHistory(value, "Text Claim", data.grounded_verdict);
      } else {
        singleResult.classList.add("hidden"); videoResults.classList.remove("hidden");
        displayVideoResults(data);
        saveToHistory(value, "YouTube", data.claims_found + " claims found");
      }
      openDrawer();
    }, 400);
  } catch (err) {
    stopScan();
    scanPanel.classList.add("hidden");
    if (err.message.indexOf("YouTube is blocking") !== -1) { showNotice("Sorry, video verification is not available on this public site. YouTube blocks transcript requests from cloud-hosted servers. Text claims work normally. Video mode works on a local network, or on a server with a non-cloud IP address."); } else { showError(err.message); }
  } finally {
    verifyBtn.disabled = false;
  }
}

document.querySelectorAll(".tab2-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab2-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(c => c.classList.add("hidden"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.getAttribute("data-tab")).classList.remove("hidden");
  });
});

function verdictClass(v) { if (v==="Supported") return "v-supported"; if (v==="Contradicted") return "v-contradicted"; if (v==="Conflicting Evidence") return "v-conflicting"; return "v-insufficient"; }
function verdictBadgeClass(v) { if (v==="Supported") return "badge-supported"; if (v==="Contradicted") return "badge-contradicted"; if (v==="Conflicting Evidence") return "badge-conflicting"; if (v==="Error") return "badge-error"; return "badge-insufficient"; }
function verdictIconChar(v) { if (v==="Supported") return String.fromCharCode(10003); if (v==="Contradicted") return String.fromCharCode(10005); if (v==="Conflicting Evidence") return "!"; return "?"; }

function displayResults(data) {
  const header = document.querySelector("#singleResult .result-header");
  header.className = "result-header " + verdictClass(data.grounded_verdict);
  document.getElementById("verdictIcon").textContent = verdictIconChar(data.grounded_verdict);
  document.getElementById("groundedVerdict").textContent = data.grounded_verdict.toUpperCase();
  document.getElementById("mlConfidenceLine").textContent = (data.ml_confidence*100).toFixed(0) + "% classifier confidence";
  document.getElementById("resultClaim").textContent = "\"" + data.claim + "\"";
  document.getElementById("mlVerdict").textContent = data.ml_verdict;
  document.getElementById("mlConfidenceSmall").textContent = (data.ml_confidence*100).toFixed(1) + "%";
  document.getElementById("evidenceCount").textContent = data.evidence.length + " sources";
  document.getElementById("explanation").textContent = data.explanation;

  const evList = document.getElementById("evidenceList");
  const srcList = document.getElementById("sourcesList");
  evList.innerHTML = ""; srcList.innerHTML = "";

  if (!data.has_relevant_evidence || data.evidence.length === 0) {
    evList.innerHTML = "<p class=\"empty-note\">No relevant evidence found.</p>";
    srcList.innerHTML = "<p class=\"empty-note\">No sources to show.</p>";
  } else {
    data.evidence.forEach(ev => {
      const contra = data.contradicting_sources && data.contradicting_sources.indexOf(ev.source) !== -1;
      const icon = contra ? String.fromCharCode(10005) : String.fromCharCode(10003);
      const style = contra ? "background:rgba(255,77,122,.15);color:#ff4d7a;" : "background:rgba(63,207,122,.15);color:#3fcf7a;";
      const tag = ev.source_type === "live_search" ? " &middot; live web" : "";

      const item = document.createElement("div");
      item.className = "evidence-item";
      item.innerHTML = "<div class=\"evidence-icon\" style=\"" + style + "\">" + icon + "</div><div class=\"evidence-body\"><strong>" + ev.title + "</strong><div class=\"evidence-meta\">" + ev.source + " &middot; " + ev.date + tag + "</div><p>" + ev.content + "</p><a href=\"" + ev.url + "\" target=\"_blank\">Read source &rarr;</a></div>";
      evList.appendChild(item);

      const s = document.createElement("div");
      s.className = "evidence-item";
      s.innerHTML = "<div class=\"evidence-body\"><strong>" + ev.source + "</strong><div class=\"evidence-meta\">" + ev.title + "</div><a href=\"" + ev.url + "\" target=\"_blank\">" + ev.url + "</a></div>";
      srcList.appendChild(s);
    });
  }
}

function displayVideoResults(data) {
  document.getElementById("videoSummary").textContent = data.claims_found + " claims found, " + data.transcript_char_count + " characters analyzed";
  const list = document.getElementById("claimCardsList");
  list.innerHTML = "";
  if (data.claims_found === 0) { list.innerHTML = "<p class=\"empty-note\">No checkable factual claims were found in this video.</p>"; return; }

  data.results.forEach(r => {
    const card = document.createElement("div");
    card.className = "claim-card";
    let evHtml = "";
    if (r.evidence && r.evidence.length > 0) {
      r.evidence.forEach(ev => {
        const tag = ev.source_type === "live_search" ? " (live web)" : " (curated)";
        evHtml += "<div class=\"claim-card-meta\"><strong>" + ev.source + tag + ":</strong> " + ev.title + "</div>";
      });
    } else evHtml = "<div class=\"claim-card-meta\">No evidence found.</div>";

    card.innerHTML = "<div class=\"claim-card-top\"><p class=\"claim-card-text\">" + r.claim + "</p><span class=\"claim-card-badge " + verdictBadgeClass(r.grounded_verdict) + "\">" + r.grounded_verdict + "</span></div><div class=\"claim-card-detail\"><p>" + r.explanation + "</p><div class=\"claim-card-meta\">ML: " + r.ml_verdict + " (" + (r.ml_confidence*100).toFixed(0) + "%) &middot; " + r.curated_count + " curated + " + r.live_count + " live</div>" + evHtml + "</div>";
    card.addEventListener("click", () => card.classList.toggle("expanded"));
    list.appendChild(card);
  });
}
