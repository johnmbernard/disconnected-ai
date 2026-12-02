(() => {
  const transcript = document.getElementById("transcript");
  const emptyState = document.getElementById("empty-state");
  const statusRow = document.getElementById("status-row");
  const composer = document.getElementById("composer");
  const questionInput = document.getElementById("question");
  const sendButton = document.getElementById("send");
  const promptChips = document.getElementById("prompt-chips");

  let busy = false;

  function autosize() {
    questionInput.style.height = "auto";
    questionInput.style.height = `${Math.min(questionInput.scrollHeight, 160)}px`;
  }

  function setBusy(next) {
    busy = next;
    sendButton.disabled = next;
    questionInput.disabled = next;
  }

  function clearEmpty() {
    if (emptyState && emptyState.parentElement) {
      emptyState.remove();
    }
  }

  function appendBubble(role, text, { pending = false } = {}) {
    clearEmpty();
    const bubble = document.createElement("article");
    bubble.className = `bubble ${role}${pending ? " pending" : ""}`;
    bubble.textContent = text;
    transcript.appendChild(bubble);
    transcript.scrollTop = transcript.scrollHeight;
    return bubble;
  }

  function renderSources(bubble, sources) {
    if (!sources || !sources.length) return;
    const wrap = document.createElement("div");
    wrap.className = "sources";
    sources.slice(0, 3).forEach((source, index) => {
      const row = document.createElement("div");
      row.className = "source";
      const title = source.title || source.path || "Untitled";
      const score = typeof source.score === "number" ? source.score.toFixed(3) : "—";
      row.innerHTML = `<strong>[${index + 1}] ${escapeHtml(title)}</strong> · score ${score}`;
      wrap.appendChild(row);
    });
    bubble.appendChild(wrap);
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function renderStatus(data) {
    statusRow.innerHTML = "";

    const mode = data?.mode || "live";
    const sample = mode === "sample";
    const ollamaOk = data?.ollama?.ok;
    const kbReady = data?.knowledge?.ready;
    const overall = sample
      ? "warn"
      : ollamaOk && kbReady
        ? "ok"
        : ollamaOk || kbReady
          ? "warn"
          : "error";

    const nodePill = document.createElement("span");
    nodePill.className = "status-pill";
    nodePill.dataset.state = overall;
    nodePill.innerHTML = `<span class="pulse"></span>${
      sample
        ? "Sample knowledge"
        : overall === "ok"
          ? "Node online"
          : overall === "warn"
            ? "Partial readiness"
            : "Node not ready"
    }`;
    statusRow.appendChild(nodePill);

    const kbPill = document.createElement("span");
    kbPill.className = "status-pill";
    kbPill.dataset.state = kbReady || sample ? "ok" : "warn";
    const chunks = data?.knowledge?.chunk_count;
    kbPill.textContent = sample
      ? `Demo corpus${chunks ? ` · ${chunks} chunks` : ""}`
      : kbReady
        ? `Knowledge ready${chunks ? ` · ${chunks} chunks` : ""}`
        : "Knowledge missing — run ingest";
    statusRow.appendChild(kbPill);

    const modelPill = document.createElement("span");
    modelPill.className = "status-pill";
    modelPill.dataset.state = sample ? "warn" : ollamaOk ? "ok" : "error";
    modelPill.textContent = sample
      ? "Extractive sample answers"
      : ollamaOk
        ? `Model ${data.knowledge.chat_model}`
        : "Ollama unreachable";
    statusRow.appendChild(modelPill);
  }

  async function refreshHealth() {
    try {
      const response = await fetch("/api/health");
      const data = await response.json();
      renderStatus(data);
      return data;
    } catch (error) {
      renderStatus({
        ollama: { ok: false },
        knowledge: { ready: false, chat_model: "—" },
      });
      return null;
    }
  }

  async function ask(question) {
    if (!question || busy) return;
    setBusy(true);
    appendBubble("user", question);
    const pending = appendBubble("assistant", "Retrieving local knowledge…", {
      pending: true,
    });

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = data.detail;
        const message = Array.isArray(detail)
          ? detail.map((item) => item.msg || JSON.stringify(item)).join("; ")
          : detail || "Request failed";
        throw new Error(message);
      }
      pending.classList.remove("pending");
      pending.textContent = data.answer || "No answer returned.";
      renderSources(pending, data.sources);
    } catch (error) {
      pending.classList.remove("pending");
      pending.textContent = error.message || "Something went wrong.";
    } finally {
      setBusy(false);
      questionInput.focus();
      transcript.scrollTop = transcript.scrollHeight;
    }
  }

  composer.addEventListener("submit", (event) => {
    event.preventDefault();
    const question = questionInput.value.trim();
    if (!question) return;
    questionInput.value = "";
    autosize();
    ask(question);
  });

  questionInput.addEventListener("input", autosize);
  questionInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      composer.requestSubmit();
    }
  });

  promptChips?.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-prompt]");
    if (!button) return;
    ask(button.dataset.prompt);
  });

  refreshHealth();
  autosize();
  questionInput.focus();
})();
