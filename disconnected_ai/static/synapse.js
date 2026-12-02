(() => {
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");
  const fileMeta = document.getElementById("file-meta");
  const jobForm = document.getElementById("job-form");
  const startJob = document.getElementById("start-job");
  const formNote = document.getElementById("form-note");
  const jobsList = document.getElementById("jobs-list");
  const jobsEmpty = document.getElementById("jobs-empty");
  const refreshJobs = document.getElementById("refresh-jobs");
  const statusRow = document.getElementById("status-row");

  let uploaded = null;
  let busy = false;
  let pollTimer = null;

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes)) return "—";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  function setNote(text, kind = "") {
    formNote.textContent = text || "";
    formNote.dataset.kind = kind;
  }

  function setBusy(next) {
    busy = next;
    startJob.disabled = next || !uploaded;
    dropzone.classList.toggle("busy", next);
  }

  function renderUpload(meta) {
    uploaded = meta;
    if (!meta) {
      fileMeta.hidden = true;
      fileMeta.textContent = "";
      startJob.disabled = true;
      return;
    }
    const entries = meta.zim?.all_entry_count;
    fileMeta.hidden = false;
    fileMeta.textContent = [
      meta.filename,
      formatBytes(meta.size),
      entries != null ? `${entries} ZIM entries` : null,
      meta.path,
    ]
      .filter(Boolean)
      .join(" · ");
    startJob.disabled = busy;
  }

  async function uploadFile(file) {
    if (!file || busy) return;
    if (!file.name.toLowerCase().endsWith(".zim")) {
      setNote("Choose a .zim archive.", "error");
      return;
    }
    setBusy(true);
    setNote("Uploading to Synapse node…");
    dropzone.classList.add("has-file");

    const body = new FormData();
    body.append("file", file, file.name);

    try {
      const response = await fetch("/api/synapse/upload", {
        method: "POST",
        body,
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Upload failed");
      }
      renderUpload(data);
      setNote("Upload ready. Start a normalize or ETL job.", "ok");
    } catch (error) {
      renderUpload(null);
      dropzone.classList.remove("has-file");
      setNote(error.message || "Upload failed", "error");
    } finally {
      setBusy(false);
    }
  }

  function statusClass(status) {
    if (status === "succeeded") return "ok";
    if (status === "failed") return "error";
    if (status === "running" || status === "queued") return "warn";
    return "loading";
  }

  function renderJobs(jobs) {
    jobsList.querySelectorAll(".job-card").forEach((node) => node.remove());
    if (!jobs.length) {
      if (jobsEmpty) jobsEmpty.hidden = false;
      return;
    }
    if (jobsEmpty) jobsEmpty.hidden = true;
    jobs.forEach((job) => {
      const card = document.createElement("article");
      card.className = "job-card";
      card.dataset.status = job.status;

      const resultBits = [];
      if (job.result?.chunk_count != null) {
        resultBits.push(`${job.result.chunk_count} chunks`);
      }
      if (job.result?.embed) {
        resultBits.push("embedded");
      }
      if (job.result?.kb_dir) {
        resultBits.push(job.result.kb_dir);
      } else if (job.result?.artifact_path) {
        resultBits.push(job.result.artifact_path);
      }
      if (job.out_dir && !resultBits.includes(job.out_dir)) {
        resultBits.push(job.out_dir);
      }

      card.innerHTML = `
        <div class="job-top">
          <span class="status-pill" data-state="${statusClass(job.status)}">
            <span class="pulse"></span>${escapeHtml(job.status)}
          </span>
          <span class="job-mode">${escapeHtml(job.mode)}</span>
        </div>
        <h3>${escapeHtml(job.solution_name || "Solution")}</h3>
        <p class="job-path">${escapeHtml(job.zim_path || "")}</p>
        <p class="job-message">${escapeHtml(job.message || "")}</p>
        ${
          job.error
            ? `<pre class="job-error">${escapeHtml(job.error)}</pre>`
            : ""
        }
        ${
          resultBits.length
            ? `<p class="job-result">${escapeHtml(resultBits.join(" · "))}</p>`
            : ""
        }
        <p class="job-id">${escapeHtml(job.id)}</p>
      `;
      jobsList.appendChild(card);
    });
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  async function loadJobs() {
    try {
      const response = await fetch("/api/synapse/jobs");
      const data = await response.json();
      const jobs = data.jobs || [];
      renderJobs(jobs);
      const active = jobs.some(
        (job) => job.status === "queued" || job.status === "running",
      );
      if (active) schedulePoll(1500);
      else clearPoll();
    } catch {
      /* keep last render */
    }
  }

  function clearPoll() {
    if (pollTimer) {
      clearTimeout(pollTimer);
      pollTimer = null;
    }
  }

  function schedulePoll(ms) {
    clearPoll();
    pollTimer = setTimeout(() => {
      void loadJobs();
    }, ms);
  }

  async function refreshHealth() {
    try {
      const response = await fetch("/api/health");
      const data = await response.json();
      statusRow.innerHTML = "";
      const pill = document.createElement("span");
      pill.className = "status-pill";
      pill.dataset.state = data.ok ? "ok" : "warn";
      pill.innerHTML = `<span class="pulse"></span>${
        data.mode === "sample" ? "Sample mode · admin ready" : "Node online · Synapse ready"
      }`;
      statusRow.appendChild(pill);

      const kb = document.createElement("span");
      kb.className = "status-pill";
      kb.dataset.state = data.knowledge?.ready ? "ok" : "warn";
      kb.textContent = data.knowledge?.ready
        ? `Knowledge · ${data.knowledge.chunk_count ?? "ready"}`
        : "Knowledge not built yet";
      statusRow.appendChild(kb);
    } catch {
      statusRow.innerHTML =
        '<span class="status-pill" data-state="error"><span class="pulse"></span>Node unreachable</span>';
    }
  }

  dropzone.addEventListener("dragenter", (event) => {
    event.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragover", (event) => {
    event.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("dragover");
  });
  dropzone.addEventListener("drop", (event) => {
    event.preventDefault();
    dropzone.classList.remove("dragover");
    const file = event.dataTransfer?.files?.[0];
    if (file) void uploadFile(file);
  });
  dropzone.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      fileInput.click();
    }
  });
  fileInput.addEventListener("change", () => {
    const file = fileInput.files?.[0];
    if (file) void uploadFile(file);
    fileInput.value = "";
  });

  jobForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!uploaded || busy) return;
    setBusy(true);
    setNote("Starting job…");
    const mode =
      jobForm.querySelector('input[name="mode"]:checked')?.value || "normalize";
    const solutionName =
      document.getElementById("solution-name").value.trim() ||
      "General Knowledge";
    const articleLimitRaw = document.getElementById("article-limit").value;
    const articleLimit = articleLimitRaw ? Number(articleLimitRaw) : null;

    try {
      const response = await fetch("/api/synapse/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          zim_path: uploaded.path,
          solution_name: solutionName,
          article_limit: articleLimit,
          mode,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Could not start job");
      }
      setNote(`Job ${data.id} ${data.status}.`, "ok");
      await loadJobs();
      schedulePoll(800);
    } catch (error) {
      setNote(error.message || "Could not start job", "error");
    } finally {
      setBusy(false);
    }
  });

  refreshJobs.addEventListener("click", () => {
    void loadJobs();
  });

  refreshHealth();
  loadJobs();
})();
