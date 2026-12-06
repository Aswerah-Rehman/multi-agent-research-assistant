"use strict";

const AGENTS = ["researcher", "analyst", "reviewer", "writer"];
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];

// Escape text before putting it in HTML, so nothing from the AI can inject markup
const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
const safeUrl = (url) => (/^https?:\/\//i.test(url || "") ? url : "");

let eventSource = null;
let currentJob = null;
let reportMarkdown = "";

const runBtn = $("#run-btn");
const topicInput = $("#topic");

/* ---------- Helpers ---------- */
function setRunning(running) {
  runBtn.disabled = running;
  runBtn.textContent = running ? "Working…" : "Run research";
}

function showError(message) {
  const el = $("#error");
  el.textContent = message;
  el.classList.remove("hidden");
}

function setStep(agent, state, message) {
  const el = $(`.step[data-agent="${agent}"]`);
  el.className = "step " + state;
  if (message !== undefined) el.querySelector(".step-msg").textContent = message;
}

function showTab(name) {
  $$(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  ["sources", "insights", "report"].forEach((p) =>
    $(`#panel-${p}`).classList.toggle("hidden", p !== name)
  );
}

function resetUI() {
  $("#error").classList.add("hidden");
  $("#results").classList.add("hidden");
  $("#report-wrap").classList.add("hidden");
  $("#report-empty").classList.remove("hidden");
  $("#progress").classList.remove("hidden");
  AGENTS.forEach((a) => setStep(a, "pending", "Waiting"));
  setStep("researcher", "active", "Searching OpenAlex…");
  currentJob = null;
  reportMarkdown = "";
  showTab("sources");
}

/* ---------- Run research (live progress via Server-Sent Events) ---------- */
function startResearch(topic) {
  if (!topic) return;
  if (eventSource) eventSource.close();
  resetUI();
  setRunning(true);

  eventSource = new EventSource("/api/research?topic=" + encodeURIComponent(topic));

  eventSource.addEventListener("progress", (ev) => handleProgress(JSON.parse(ev.data)));

  eventSource.addEventListener("done", (ev) => {
    eventSource.close();
    eventSource = null;
    setRunning(false);
    showResults(JSON.parse(ev.data));
  });

  eventSource.addEventListener("failure", (ev) => {
    eventSource.close();
    eventSource = null;
    setRunning(false);
    showError("Something went wrong: " + JSON.parse(ev.data).message);
  });

  // Connection problems (server stopped, network lost)
  eventSource.onerror = () => {
    if (!eventSource) return;
    eventSource.close();
    eventSource = null;
    setRunning(false);
    showError("The connection to the server was lost. Is it still running?");
  };
}

function handleProgress({ agent, message, retry }) {
  const i = AGENTS.indexOf(agent);
  setStep(agent, "done", message);
  const next = AGENTS[i + 1];
  if (next && next !== "writer") setStep(next, "active", "Working…");
  for (let j = i + 2; j < AGENTS.length - 1; j++) setStep(AGENTS[j], "pending", "Waiting");
  if (retry) {
    setStep("researcher", "active", "Searching again with new queries…");
    setStep("analyst", "pending", "Waiting");
  }
}

/* ---------- Show results ---------- */
function showResults(result) {
  currentJob = result;
  $("#stat-found").textContent = result.stats.found;
  $("#stat-analysed").textContent = result.stats.analysed;
  $("#stat-approved").textContent = result.stats.approved;
  $("#stat-rounds").textContent = result.stats.rounds;

  renderSources(result.sources);

  const fill = (id, items, empty) => {
    $(id).innerHTML = (items.length ? items : [empty]).map((t) => `<li>${esc(t)}</li>`).join("");
  };
  fill("#themes", result.themes, "None identified.");
  fill("#gaps", result.gaps, "No gaps stated in the reviewed abstracts.");
  fill("#contradictions", result.contradictions, "");
  $("#contradictions-card").classList.toggle("hidden", result.contradictions.length === 0);

  setStep("writer", "pending", "Waiting for your approval");
  $("#results").classList.remove("hidden");
}

function renderSources(sources) {
  const list = $("#source-list");
  list.innerHTML = sources
    .map((s) => {
      const url = safeUrl(s.url);
      return `
      <article class="source ${s.usable ? "" : "flagged"}">
        <label class="source-head">
          <input type="checkbox" class="src-check" value="${esc(s.id)}" ${s.usable ? "checked" : ""}>
          <span class="source-title">${esc(s.title)}</span>
        </label>
        <div class="meta">
          <span>${esc(s.year ?? "n.d.")}</span>
          <span>${esc(s.citations)} citations</span>
          ${url ? `<a href="${esc(url)}" target="_blank" rel="noopener">Open paper ↗</a>` : ""}
          <span class="badge ${s.usable ? "ok" : "bad"}">${s.usable ? "Approved" : "Rejected"}</span>
        </div>
        ${s.issues.length ? `<ul class="issues">${s.issues.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>` : ""}
        <details>
          <summary>What the Analyst found</summary>
          <p><strong>Method:</strong> ${esc(s.method)}</p>
          <ul>${s.findings.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>
          <p><strong>Evidence quote</strong>
            <span class="${s.quote_verified ? "verified" : "unverified"}">
              (${s.quote_verified ? "✅ verified in abstract" : "⚠️ not found in abstract"})
            </span>: <em>${esc(s.quote)}</em></p>
        </details>
      </article>`;
    })
    .join("");
  $$(".src-check").forEach((cb) => cb.addEventListener("change", updateSelectedCount));
  updateSelectedCount();
}

const selectedIds = () => $$(".src-check:checked").map((c) => c.value);
function updateSelectedCount() {
  $("#selected-count").textContent = `${selectedIds().length} selected`;
}

/* ---------- Generate the report ---------- */
async function generateReport() {
  const ids = selectedIds();
  if (!ids.length) {
    alert("Select at least one source first.");
    return;
  }
  const btn = $("#generate-btn");
  btn.disabled = true;
  btn.textContent = "Writing…";
  setStep("writer", "active", "Writing the report…");
  $("#error").classList.add("hidden");

  try {
    const res = await fetch("/api/report", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_id: currentJob.job_id, selected_ids: ids }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "The report could not be generated.");
    }
    const data = await res.json();
    reportMarkdown = data.markdown;
    $("#report-body").innerHTML = renderMarkdown(reportMarkdown);
    $("#report-empty").classList.add("hidden");
    $("#report-wrap").classList.remove("hidden");
    setStep("writer", "done", `Report written from ${ids.length} sources`);
    showTab("report");
  } catch (err) {
    setStep("writer", "pending", "Failed");
    showError(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "✍️ Generate report";
  }
}

/* ---------- Tiny, safe Markdown renderer for our report format ---------- */
function inline(text) {
  let t = esc(text);
  t = t.replace(/\*([^*]+)\*/g, "<em>$1</em>");
  t = t.replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
  t = t.replace(/\[(\d+)\]/g, '<sup class="cite">[$1]</sup>');
  return t;
}

function renderMarkdown(md) {
  const out = [];
  let list = null;
  const close = () => {
    if (list) { out.push(`</${list}>`); list = null; }
  };
  for (const raw of md.split("\n")) {
    const line = raw.trimEnd();
    let m;
    if (!line.trim()) { close(); continue; }
    if (line.startsWith("# ")) { close(); out.push(`<h1>${inline(line.slice(2))}</h1>`); }
    else if (line.startsWith("## ")) { close(); out.push(`<h2>${inline(line.slice(3))}</h2>`); }
    else if (line.startsWith("- ")) {
      if (list !== "ul") { close(); out.push("<ul>"); list = "ul"; }
      out.push(`<li>${inline(line.slice(2))}</li>`);
    } else if ((m = line.match(/^\d+\.\s+(.*)/))) {
      if (list !== "ol") { close(); out.push("<ol>"); list = "ol"; }
      out.push(`<li>${inline(m[1])}</li>`);
    } else { close(); out.push(`<p>${inline(line)}</p>`); }
  }
  close();
  return out.join("");
}

/* ---------- Downloads ---------- */
function download(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

async function downloadPdf() {
  try {
    const res = await fetch("/api/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ markdown: reportMarkdown }),
    });
    if (!res.ok) throw new Error("PDF export failed.");
    download(await res.blob(), "report.pdf");
  } catch (err) {
    showError(err.message);
  }
}

/* ---------- Wire up the page ---------- */
$("#topic-form").addEventListener("submit", (e) => {
  e.preventDefault();
  startResearch(topicInput.value.trim());
});
$$(".chip").forEach((chip) =>
  chip.addEventListener("click", () => {
    topicInput.value = chip.textContent;
    topicInput.focus();
  })
);
$$(".tab").forEach((tab) => tab.addEventListener("click", () => showTab(tab.dataset.tab)));
$("#generate-btn").addEventListener("click", generateReport);
$("#dl-md").addEventListener("click", () =>
  download(new Blob([reportMarkdown], { type: "text/markdown" }), "report.md")
);
$("#dl-pdf").addEventListener("click", downloadPdf);
