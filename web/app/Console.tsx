"use client";

import { FormEvent, useEffect, useRef, useState } from "react";

type Source = {
  score: number;
  title?: string;
  path?: string;
  text?: string;
};

type Health = {
  mode?: string;
  ollama?: { ok?: boolean };
  knowledge?: {
    ready?: boolean;
    chunk_count?: number;
    chat_model?: string;
  };
};

type Message = {
  id: string;
  role: "user" | "assistant";
  text: string;
  pending?: boolean;
  sources?: Source[];
};

const PROMPTS = [
  "What is your knowledge base currently?",
  "What is Project Raven?",
  "How long does the Raven Node battery last?",
  "What is a 100-year flood?",
];

export function Console() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [health, setHealth] = useState<Health | null>(null);
  const transcriptRef = useRef<HTMLElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const response = await fetch("/api/health");
        const data = await response.json();
        if (!cancelled) setHealth(data);
      } catch {
        if (!cancelled) setHealth({ mode: "sample", knowledge: { ready: true } });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const el = transcriptRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages]);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [question]);

  async function ask(nextQuestion: string) {
    const cleaned = nextQuestion.trim();
    if (!cleaned || busy) return;
    setBusy(true);
    setQuestion("");
    const pendingId = `a-${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      { id: `u-${Date.now()}`, role: "user", text: cleaned },
      {
        id: pendingId,
        role: "assistant",
        text: "Retrieving local knowledge…",
        pending: true,
      },
    ]);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: cleaned }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = data.detail;
        const message = Array.isArray(detail)
          ? detail.map((item: { msg?: string }) => item.msg || JSON.stringify(item)).join("; ")
          : detail || "Request failed";
        throw new Error(message);
      }
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === pendingId
            ? {
                ...msg,
                pending: false,
                text: data.answer || "No answer returned.",
                sources: data.sources || [],
              }
            : msg,
        ),
      );
    } catch (error) {
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === pendingId
            ? {
                ...msg,
                pending: false,
                text: error instanceof Error ? error.message : "Something went wrong.",
              }
            : msg,
        ),
      );
    } finally {
      setBusy(false);
      textareaRef.current?.focus();
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void ask(question);
  }

  const sample = (health?.mode || "sample") === "sample";
  const ollamaOk = Boolean(health?.ollama?.ok);
  const kbReady = Boolean(health?.knowledge?.ready);
  const chunks = health?.knowledge?.chunk_count;

  return (
    <>
      <div className="atmosphere" aria-hidden="true" />
      <div className="grid-fade" aria-hidden="true" />

      <div className="shell">
        <header className="masthead">
          <p className="eyebrow">Offline · DDIL · Test console</p>
          <h1 className="brand">Disconnected AI</h1>
          <p className="tagline">
            Ask the local knowledge base. Live RAG uses Ollama + FAISS on a node;
            sample mode keeps this playground usable while we build.
          </p>
          <div className="status-row" aria-live="polite">
            <span className="status-pill" data-state={sample ? "warn" : "ok"}>
              <span className="pulse" />
              {sample ? "Sample knowledge" : "Node online"}
            </span>
            <span className="status-pill" data-state={kbReady || sample ? "ok" : "warn"}>
              {sample
                ? `Demo corpus${chunks ? ` · ${chunks} chunks` : ""}`
                : kbReady
                  ? `Knowledge ready${chunks ? ` · ${chunks} chunks` : ""}`
                  : "Knowledge missing"}
            </span>
            <span
              className="status-pill"
              data-state={sample ? "warn" : ollamaOk ? "ok" : "error"}
            >
              {sample
                ? "Extractive sample answers"
                : ollamaOk
                  ? `Model ${health?.knowledge?.chat_model}`
                  : "Ollama unreachable"}
            </span>
          </div>
        </header>

        <main className="stage">
          <section
            className="transcript"
            ref={transcriptRef as React.RefObject<HTMLElement>}
            aria-label="Conversation"
          >
            {messages.length === 0 ? (
              <div className="empty">
                <p className="empty-lead">Ready when you are.</p>
                <p className="empty-copy">
                  Questions are answered from sample knowledge here, or from a live
                  backpack node when configured.
                </p>
                <div className="prompts">
                  {PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => void ask(prompt)}
                      disabled={busy}
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message) => (
                <article
                  key={message.id}
                  className={`bubble ${message.role}${message.pending ? " pending" : ""}`}
                >
                  {message.text}
                  {message.sources && message.sources.length > 0 ? (
                    <div className="sources">
                      {message.sources.slice(0, 3).map((source, index) => {
                        const title = source.title || source.path || "Untitled";
                        const score =
                          typeof source.score === "number"
                            ? source.score.toFixed(3)
                            : "—";
                        return (
                          <div className="source" key={`${message.id}-${index}`}>
                            <strong>
                              [{index + 1}] {title}
                            </strong>{" "}
                            · score {score}
                          </div>
                        );
                      })}
                    </div>
                  ) : null}
                </article>
              ))
            )}
          </section>

          <form className="composer" onSubmit={onSubmit} autoComplete="off">
            <label className="sr-only" htmlFor="question">
              Ask a question
            </label>
            <textarea
              id="question"
              ref={textareaRef}
              name="question"
              rows={1}
              placeholder="Ask the local knowledge base…"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  void ask(question);
                }
              }}
              disabled={busy}
              required
            />
            <button type="submit" className="send" disabled={busy}>
              <span>Send</span>
            </button>
          </form>
        </main>
      </div>
    </>
  );
}
