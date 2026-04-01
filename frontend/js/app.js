/* ================================================================
   PyDeadScan — Frontend Application Logic
   ================================================================ */

const API_BASE = "";  // same origin

// ── DOM references ─────────────────────────────────────────────── //
const $  = (id) => document.getElementById(id);
const $$ = (sel) => document.querySelectorAll(sel);

const codeEditor    = $("codeEditor");
const lineNumbers   = $("lineNumbers");
const fileNameInput = $("fileNameInput");
const lineCount     = $("lineCount");
const charCount     = $("charCount");

const scanBtn       = $("scanBtn");
const removeBtn     = $("removeBtn");
const reportBtn     = $("reportBtn");
const clearBtn      = $("clearBtn");
const loadSampleBtn = $("loadSampleBtn");
const fileUpload    = $("fileUpload");

const statsGrid     = $("statsGrid");
const noIssues      = $("noIssues");

const errorBanner   = $("errorBanner");
const errorTitle    = $("errorTitle");
const errorMessage  = $("errorMessage");
const errorClose    = $("errorClose");
const summarySection= $("summarySection");
const findingsSection=$("findingsSection");
const findingsBody  = $("findingsBody");
const categoryBars  = $("categoryBars");
const resultsSubtitle=$("resultsSubtitle");

const removeModal   = $("removeModal");
const modalClose    = $("modalClose");
const modalCancel   = $("modalCancel");
const modalConfirm  = $("modalConfirm");
const modalStats    = $("modalStats");

const loadingOverlay= $("loadingOverlay");
const toastContainer= $("toastContainer");
const bgParticles   = $("bgParticles");

// ── State ──────────────────────────────────────────────────────── //
let lastScanResult = null;
let currentErrorLine = null;

// ── Init ───────────────────────────────────────────────────────── //
document.addEventListener("DOMContentLoaded", () => {
  initParticles();
  initLineNumbers();
  initNavigation();
  initEditor();
  initActions();
  initPipeline();
  
  if (errorClose) {
    errorClose.addEventListener("click", () => {
      errorBanner.style.display = "none";
      currentErrorLine = null;
      updateLineNumbers();
    });
  }
});

// ================================================================ //
//  Background Particles
// ================================================================ //
function initParticles() {
  for (let i = 0; i < 40; i++) {
    const p = document.createElement("div");
    p.classList.add("particle");
    p.style.left  = Math.random() * 100 + "%";
    p.style.animationDelay    = Math.random() * 12 + "s";
    p.style.animationDuration = 10 + Math.random() * 8 + "s";
    const colors = ["#818cf8", "#06b6d4", "#a78bfa", "#ec4899", "#22c55e"];
    p.style.background = colors[Math.floor(Math.random() * colors.length)];
    bgParticles.appendChild(p);
  }
}

// ================================================================ //
//  Navigation (section switching)
// ================================================================ //
function initNavigation() {
  $$(".nav-link").forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      const section = link.dataset.section;
      switchSection(section);
    });
  });
}

function switchSection(name) {
  $$(".section").forEach((s) => s.classList.remove("active-section"));
  $$(".nav-link").forEach((l) => l.classList.remove("active"));

  const target = $(`${name}-section`);
  if (target) {
    target.classList.add("active-section");
    // Re-trigger animation
    target.style.animation = "none";
    target.offsetHeight; // reflow
    target.style.animation = "";
  }

  const navLink = document.querySelector(`.nav-link[data-section="${name}"]`);
  if (navLink) navLink.classList.add("active");
}

// ================================================================ //
//  Line Numbers
// ================================================================ //
function initLineNumbers() {
  updateLineNumbers();
  codeEditor.addEventListener("input", updateLineNumbers);
  codeEditor.addEventListener("scroll", () => {
    lineNumbers.scrollTop = codeEditor.scrollTop;
  });
}

function updateLineNumbers(deadLines) {
  const lines = codeEditor.value.split("\n");
  const count = lines.length;
  const deadSet = new Set(Array.isArray(deadLines) ? deadLines : []);

  let html = "";
  for (let i = 1; i <= count; i++) {
    let cls = "ln";
    if (currentErrorLine === i) {
      cls += " syntax-error";
    } else if (deadSet.has(i)) {
      cls += " dead-line";
    }
    html += `<span class="${cls}">${i}</span>`;
  }
  lineNumbers.innerHTML = html;

  // Update footer stats
  lineCount.textContent = `${count} line${count !== 1 ? "s" : ""}`;
  charCount.textContent = `${codeEditor.value.length} characters`;
}

// ================================================================ //
//  Editor controls
// ================================================================ //
function initEditor() {
  // Clear error line and banner on typing
  codeEditor.addEventListener("input", () => {
    if (currentErrorLine !== null) {
      currentErrorLine = null;
      errorBanner.style.display = "none";
    }
    updateLineNumbers();
  });

  // Tab key inserts 4 spaces
  codeEditor.addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const start = codeEditor.selectionStart;
      const end   = codeEditor.selectionEnd;
      codeEditor.value = codeEditor.value.substring(0, start) + "    " + codeEditor.value.substring(end);
      codeEditor.selectionStart = codeEditor.selectionEnd = start + 4;
      if (currentErrorLine !== null) {
        currentErrorLine = null;
        errorBanner.style.display = "none";
      }
      updateLineNumbers();
    }
  });

  // Clear
  clearBtn.addEventListener("click", () => {
    codeEditor.value = "";
    currentErrorLine = null;
    errorBanner.style.display = "none";
    updateLineNumbers();
    resetResults();
    toast("Editor cleared", "info");
  });

  // Upload
  fileUpload.addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (!file) return;
    if (!file.name.endsWith(".py")) {
      toast("Only .py files are supported", "error");
      return;
    }
    const reader = new FileReader();
    reader.onload = (ev) => {
      codeEditor.value = ev.target.result;
      fileNameInput.value = file.name;
      currentErrorLine = null;
      errorBanner.style.display = "none";
      updateLineNumbers();
      resetResults();
      toast(`Loaded ${file.name}`, "success");
    };
    reader.readAsText(file);
    fileUpload.value = "";
  });

  // Load sample
  loadSampleBtn.addEventListener("click", loadSample);
}

function loadSample() {
  const sample = `"""
Sample Python file with intentional dead code.
Used to test PyDeadScan across all 6 dead code categories.
"""

# ── UNUSED IMPORTS ──────────────────────────────
import os                          # Used below
import sys                         # UNUSED
import json                        # UNUSED
from collections import OrderedDict  # UNUSED

# ── UNUSED VARIABLES ────────────────────────────
unused_config = {"debug": True}     # UNUSED
temp_data = [1, 2, 3]              # UNUSED
magic_number = 42                  # UNUSED


# ── Used function (should NOT be flagged) ───────
def greet(name: str) -> str:
    """Return a greeting string."""
    return f"Hello, {name}!"


# ── UNUSED FUNCTIONS ────────────────────────────
def helper_old():
    """An old helper that nobody calls."""
    print("I am never called")
    return True


def deprecated_calc(a, b):
    """Deprecated calculation function."""
    result = a * b + 100
    return result


# ── UNUSED CLASSES ──────────────────────────────
class LegacyParser:
    """A parser class never instantiated."""
    def __init__(self):
        self.data = []

    def parse(self, text):
        return text.split(",")


class OldFormatter:
    """Formatter nobody uses."""
    def format(self, value):
        return str(value).upper()


# ── UNREACHABLE CODE ────────────────────────────
def compute_sum(a, b):
    """Has unreachable code after return."""
    total = a + b
    return total
    extra = total * 2               # UNREACHABLE
    print("This never runs")        # UNREACHABLE


def check_value(x):
    """Has unreachable code after raise."""
    if x < 0:
        raise ValueError("Negative!")
        print("After raise")        # UNREACHABLE
    return x


# ── DEAD CONDITION ──────────────────────────────
def conditional_example():
    """Contains an if-False dead condition."""
    x = 10
    if False:                        # DEAD_CONDITION
        x = x + 999
    return x


# ── Live code ───────────────────────────────────
def main():
    cwd = os.getcwd()
    print(f"Working directory: {cwd}")
    message = greet("PyDeadScan")
    print(message)
    print(f"Sum: {compute_sum(3, 7)}")
    print(f"Value: {check_value(5)}")
    print(f"Conditional: {conditional_example()}")


if __name__ == "__main__":
    main()

leftover = "this is never used"     # UNUSED
`;

  codeEditor.value = sample;
  fileNameInput.value = "sample_test.py";
  currentErrorLine = null;
  errorBanner.style.display = "none";
  updateLineNumbers();
  resetResults();
  toast("Sample code loaded", "success");
}

// ================================================================ //
//  Actions: Scan, Remove, Report
// ================================================================ //
function initActions() {
  scanBtn.addEventListener("click", doScan);
  removeBtn.addEventListener("click", showRemoveModal);
  reportBtn.addEventListener("click", doReport);
  modalClose.addEventListener("click", closeModal);
  modalCancel.addEventListener("click", closeModal);
  modalConfirm.addEventListener("click", doRemove);

  // Close modal on overlay click
  removeModal.addEventListener("click", (e) => {
    if (e.target === removeModal) closeModal();
  });
}

async function doScan() {
  const source = codeEditor.value;
  if (!source.trim()) {
    toast("Please enter some Python code first", "error");
    return;
  }

  showLoading();
  animatePipeline("start");

  try {
    const res = await fetch(`${API_BASE}/api/scan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source: source,
        filename: fileNameInput.value || "input.py",
      }),
    });
    const data = await res.json();

    if (data.error) {
      if (data.error_line) {
        currentErrorLine = data.error_line;
        errorTitle.textContent = "Syntax Error";
        errorMessage.textContent = data.error;
        errorBanner.style.display = "flex";
        
        switchSection("editor");
        updateLineNumbers();
      }
      
      animatePipeline("error", data.phase || 2);
      toast(`Scan failed: ${data.error}`, "error");
      hideLoading();
      return;
    }

    currentErrorLine = null;
    errorBanner.style.display = "none";
    lastScanResult = data;
    await animatePipeline("complete", 6, data.pipeline_stats);
    renderResults(data);
    switchSection("results");

    removeBtn.disabled = false;
    reportBtn.disabled = false;

    // Highlight dead lines in editor
    const deadLines = data.findings.map((f) => f.line);
    updateLineNumbers(deadLines);

    const msg = data.dead_code_lines > 0
      ? `Found ${data.dead_code_lines} dead code lines`
      : "No dead code found!";
    toast(msg, data.dead_code_lines > 0 ? "info" : "success");
  } catch (err) {
    toast(`Network error: ${err.message}`, "error");
    animatePipeline("error", 1);
  } finally {
    hideLoading();
  }
}

async function doReport() {
  if (!lastScanResult) return;

  try {
    const res = await fetch(`${API_BASE}/api/report`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source: codeEditor.value,
        filename: fileNameInput.value || "input.py",
      }),
    });
    const data = await res.json();

    if (data.error) {
      toast(`Report failed: ${data.error}`, "error");
      return;
    }

    // Download as JSON
    const blob = new Blob([JSON.stringify(data.report, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const baseName = fileNameInput.value.replace(".py", "");
    a.href = url;
    a.download = `${baseName}_deadcode_report.json`;
    a.click();
    URL.revokeObjectURL(url);
    toast("Report downloaded", "success");
  } catch (err) {
    toast(`Error: ${err.message}`, "error");
  }
}

function showRemoveModal() {
  if (!lastScanResult) return;

  const highCount = lastScanResult.findings.filter((f) => f.confidence === "HIGH").length;
  const medCount  = lastScanResult.findings.filter((f) => f.confidence === "MEDIUM").length;
  const lowCount  = lastScanResult.findings.filter((f) => f.confidence === "LOW").length;

  modalStats.innerHTML = `
    <div class="ms-row"><span>HIGH confidence lines to remove:</span><span class="ms-value" style="color:var(--clr-high)">${highCount}</span></div>
    <div class="ms-row"><span>MEDIUM confidence lines to remove:</span><span class="ms-value" style="color:var(--clr-medium)">${medCount}</span></div>
    <div class="ms-row"><span>LOW confidence lines preserved:</span><span class="ms-value" style="color:var(--clr-low)">${lowCount}</span></div>
    <div class="ms-row" style="border-top:1px solid rgba(255,255,255,0.06);padding-top:6px;margin-top:4px"><span>Total lines to remove:</span><span class="ms-value">${highCount + medCount}</span></div>
  `;

  removeModal.classList.add("open");
}

function closeModal() {
  removeModal.classList.remove("open");
}

async function doRemove() {
  closeModal();
  showLoading();

  try {
    const res = await fetch(`${API_BASE}/api/remove`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source: codeEditor.value,
        findings: lastScanResult.findings,
      }),
    });
    const data = await res.json();

    if (data.error) {
      toast(`Remove failed: ${data.error}`, "error");
      hideLoading();
      return;
    }

    // Download cleaned file
    const blob = new Blob([data.cleaned_source], { type: "text/x-python" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const baseName = fileNameInput.value.replace(".py", "");
    a.href = url;
    a.download = `${baseName}_cleaned.py`;
    a.click();
    URL.revokeObjectURL(url);

    toast(
      `Cleaned file downloaded! Removed ${data.removed_lines} lines, ${data.remaining_lines} remaining.`,
      "success"
    );
  } catch (err) {
    toast(`Error: ${err.message}`, "error");
  } finally {
    hideLoading();
  }
}

// ================================================================ //
//  Render Results
// ================================================================ //
function renderResults(data) {
  const { total_lines, dead_code_lines, findings, summary } = data;
  const clean = total_lines - dead_code_lines;
  const pct = total_lines > 0 ? ((dead_code_lines / total_lines) * 100).toFixed(1) : 0;

  // Stats cards
  $("statTotalLines").textContent = total_lines;
  $("statDeadLines").textContent  = dead_code_lines;
  $("statCleanLines").textContent = clean;
  $("statPct").textContent        = `${pct}%`;
  statsGrid.style.display = "grid";

  resultsSubtitle.textContent = `Scanned ${fileNameInput.value} - ${total_lines} lines analysed.`;

  if (findings.length === 0) {
    noIssues.style.display = "block";
    summarySection.style.display = "none";
    findingsSection.style.display = "none";
    return;
  }

  noIssues.style.display = "none";

  // Category bars
  const maxCount = Math.max(...summary.map((s) => s.count), 1);
  categoryBars.innerHTML = summary
    .map((s) => {
      const catClass = "cat-" + s.category.toLowerCase().replace(/_/g, "-");
      const w = Math.max((s.count / maxCount) * 100, 8);
      return `
        <div class="cat-bar">
          <span class="cat-label">${s.category}</span>
          <div class="cat-track">
            <div class="cat-fill ${catClass}" style="width:${w}%">${s.count}</div>
          </div>
          <span class="cat-count">${s.count}</span>
        </div>`;
    })
    .join("");
  summarySection.style.display = "block";

  // Findings table
  renderFindings(findings);
  findingsSection.style.display = "block";

  // Filters
  initFilters(findings);
}

function renderFindings(findings, filter) {
  const filtered = filter && filter !== "all"
    ? findings.filter((f) => f.confidence === filter)
    : findings;

  findingsBody.innerHTML = filtered
    .map(
      (f) => `
      <tr>
        <td class="cell-line">${f.line}</td>
        <td><span class="badge badge-${f.category}">${f.category}</span></td>
        <td><span class="conf-pill conf-${f.confidence}"><span class="dot"></span>${f.confidence}</span></td>
        <td class="cell-snippet" title="${escapeHtml(f.snippet)}">${escapeHtml(f.snippet)}</td>
      </tr>`
    )
    .join("");
}

function initFilters(findings) {
  $$(".filter-btn").forEach((btn) => {
    // Remove existing listeners by cloning
    const newBtn = btn.cloneNode(true);
    btn.replaceWith(newBtn);

    newBtn.addEventListener("click", () => {
      $$(".filter-btn").forEach((b) => b.classList.remove("active"));
      newBtn.classList.add("active");
      renderFindings(findings, newBtn.dataset.filter);
    });
  });
}

function resetResults() {
  lastScanResult = null;
  removeBtn.disabled = true;
  reportBtn.disabled = true;
  statsGrid.style.display = "none";
  noIssues.style.display = "none";
  summarySection.style.display = "none";
  findingsSection.style.display = "none";
  findingsBody.innerHTML = "";
  resultsSubtitle.textContent = "Run a scan to see dead code findings.";
  resetPipeline();
}

// ================================================================ //
//  Pipeline Animation
// ================================================================ //
const STEP_LABELS = {
  1: { run: "Tokenizing...",          done: (s) => `${s.tokens} tokens extracted` },
  2: { run: "Building AST...",        done: () => "AST built successfully" },
  3: { run: "Collecting names...",    done: (s) => `${s.definitions} defs, ${s.usages} usages` },
  4: { run: "Analysing flow...",      done: (s) => `${s.dead_items_raw} dead items detected` },
  5: { run: "Classifying...",         done: () => "Confidence scores assigned" },
  6: { run: "Generating report...",   done: () => "TAC report generated" },
};

function initPipeline() {
  resetPipeline();
}

function resetPipeline() {
  for (let i = 1; i <= 6; i++) {
    const step = $(`step-${i}`);
    step.classList.remove("completed", "running", "error");
    $(`stepStat${i}`).textContent = "Waiting...";
  }
}

function animatePipeline(mode, upTo, stats) {
  return new Promise((resolve) => {
    resetPipeline();
    switchSection("pipeline");

    if (mode === "error") {
      let i = 1;
      const iv = setInterval(() => {
        if (i > 6) { clearInterval(iv); resolve(); return; }
        const step = $(`step-${i}`);
        if (i < upTo) {
          step.classList.add("completed");
          $(`stepStat${i}`).textContent = "Passed";
        } else if (i === upTo) {
          step.classList.add("error");
          $(`stepStat${i}`).textContent = "Error!";
          clearInterval(iv);
          resolve();
          return;
        }
        i++;
      }, 200);
      return;
    }

    // mode === "start" or "complete"
    let i = 1;
    const iv = setInterval(() => {
      if (i > 6) {
        clearInterval(iv);
        resolve();
        return;
      }

      // Mark previous as completed
      if (i > 1) {
        const prev = $(`step-${i - 1}`);
        prev.classList.remove("running");
        prev.classList.add("completed");
        const label = STEP_LABELS[i - 1];
        $(`stepStat${i - 1}`).textContent = stats
          ? label.done(stats)
          : "Completed";
      }

      const step = $(`step-${i}`);
      step.classList.add("running");
      $(`stepStat${i}`).textContent = STEP_LABELS[i].run;

      if (i === 6 && mode === "complete") {
        setTimeout(() => {
          step.classList.remove("running");
          step.classList.add("completed");
          const label = STEP_LABELS[6];
          $(`stepStat6`).textContent = stats ? label.done(stats) : "Completed";
          resolve();
        }, 300);
      }

      i++;
    }, 350);
  });
}

// ================================================================ //
//  Utilities
// ================================================================ //
function showLoading() {
  loadingOverlay.classList.add("active");
}
function hideLoading() {
  loadingOverlay.classList.remove("active");
}

function toast(message, type = "info") {
  const t = document.createElement("div");
  t.className = `toast toast-${type}`;
  t.textContent = message;
  toastContainer.appendChild(t);
  setTimeout(() => t.remove(), 3600);
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}
