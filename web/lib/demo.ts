export type DemoSource = {
  score: number;
  title: string;
  path: string;
  source: string;
  text: string;
  chunk_index: number;
};

type Chunk = {
  id: number;
  title: string;
  path: string;
  text: string;
  chunk_index: number;
};

const DEMO_CHUNKS: Chunk[] = [
  {
    id: 0,
    title: "Project Raven",
    path: "sample/raven.txt",
    chunk_index: 0,
    text: "Project Raven is a fictional emergency communications system. Project Raven uses a device called the Raven Node.",
  },
  {
    id: 1,
    title: "Raven Node power",
    path: "sample/raven.txt",
    chunk_index: 1,
    text: "The Raven Node operates on battery power for 18 hours. The Raven Node is designed for portable field use.",
  },
  {
    id: 2,
    title: "Raven activation",
    path: "sample/raven.txt",
    chunk_index: 2,
    text: "The emergency activation code for Project Raven is BLUE-742. The activation code should only be used during emergency procedures.",
  },
  {
    id: 3,
    title: "Raven maintenance",
    path: "sample/raven.txt",
    chunk_index: 3,
    text: "The primary maintenance interval for the Raven Node is every 90 days. Maintenance includes inspection of the battery and communications hardware.",
  },
  {
    id: 4,
    title: "100-year flood",
    path: "sample/climate.txt",
    chunk_index: 0,
    text: "A 100-year flood is a flood event that has a 1% chance of being equaled or exceeded in any given year. The term describes probability, not a schedule — such floods can occur more than once in a century.",
  },
  {
    id: 5,
    title: "100% renewable energy",
    path: "sample/climate.txt",
    chunk_index: 1,
    text: "100% renewable energy means electricity and other energy services are supplied entirely from renewable sources such as wind, solar, hydro, and geothermal, without fossil fuels for that energy mix.",
  },
  {
    id: 6,
    title: "1808 mystery eruption",
    path: "sample/climate.txt",
    chunk_index: 2,
    text: "The 1808 mystery eruption refers to a large volcanic eruption inferred from ice-core sulfate and historical haze reports. Its exact volcano remains uncertain; candidates have been proposed in the southwest Pacific.",
  },
];

const META_PATTERNS = [
  /\b(what(?:'s| is)|describe|show|summarize|list|tell me)\b.*\b(your |the |current )?(knowledge\s*base|kb|corpus|index)\b/i,
  /\b(knowledge\s*base|kb|corpus|index)\b.*\b(status|summary|currently|current|loaded|ingested|contain|using|have)\b/i,
  /\bhow many (chunks|documents|articles|sources)\b/i,
  /\bwhat (mode|source|sources)\b.*\b(knowledge|running|using|are you)\b/i,
  /\b(are you|you(?:'re| are)) (in )?(sample|live|demo) mode\b/i,
  /\bknowledge\s*base\s+(status|summary|info|information)\b/i,
];

export function isKbMetaQuestion(question: string): boolean {
  const text = (question || "").trim();
  if (!text) return false;
  return META_PATTERNS.some((pattern) => pattern.test(text));
}

function uniquePreserve(items: string[]): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of items) {
    const key = item.trim();
    if (!key || seen.has(key)) continue;
    seen.add(key);
    out.push(key);
  }
  return out;
}

export function formatSampleKbSummary(): string {
  const paths = uniquePreserve(DEMO_CHUNKS.map((chunk) => chunk.path));
  const titles = uniquePreserve(DEMO_CHUNKS.map((chunk) => chunk.title));
  const lines = [
    "I'm currently in sample mode — not answering from an ingested Kiwix/FAISS knowledge base.",
    "",
    "Knowledge directory: sample",
    `Chunk count: ${DEMO_CHUNKS.length}`,
    "Source type: sample",
    "Source paths:",
    ...paths.map((path) => `  - ${path}`),
    `Titles: ${titles.join(", ")}`,
    "",
    "Sample mode uses a small Project Raven + climate demo corpus (~7 chunks), not an ingested Kiwix ZIM.",
    "",
    "Product default for live nodes is knowledge/kiwix after ZIM ingest with local Ollama + FAISS.",
  ];
  return lines.join("\n");
}

function tokens(text: string): Set<string> {
  return new Set(
    (text.toLowerCase().match(/[a-z0-9]+/g) || []).filter((t) => t.length > 2),
  );
}

export function retrieveDemo(question: string, topK = 3): DemoSource[] {
  const queryTokens = tokens(question);
  const scored = DEMO_CHUNKS.map((record) => {
    const haystack = tokens(`${record.title} ${record.text}`);
    let overlap = 0;
    for (const token of queryTokens) {
      if (haystack.has(token)) overlap += 1;
    }
    const score = queryTokens.size ? overlap / queryTokens.size : 0.1;
    return {
      score,
      title: record.title,
      path: record.path,
      source: "sample",
      text: record.text,
      chunk_index: record.chunk_index,
    };
  })
    .filter((hit) => hit.score > 0)
    .sort((a, b) => b.score - a.score);

  if (!scored.length) {
    const fallback = DEMO_CHUNKS[0];
    return [
      {
        score: 0.05,
        title: fallback.title,
        path: fallback.path,
        source: "sample",
        text: fallback.text,
        chunk_index: fallback.chunk_index,
      },
    ];
  }
  return scored.slice(0, topK);
}

export function answerDemo(question: string, topK = 3) {
  if (isKbMetaQuestion(question)) {
    return {
      question,
      answer: formatSampleKbSummary(),
      mode: "sample" as const,
      sources: [] as DemoSource[],
    };
  }

  const sources = retrieveDemo(question, topK);
  if (!sources.length || sources[0].score < 0.15) {
    return {
      question,
      answer:
        "I don't know based on the provided knowledge. (Sample mode — point DISCONNECTED_AI_API_URL at a live node for full RAG.)",
      mode: "sample" as const,
      sources,
    };
  }
  const excerpts = sources
    .slice(0, 2)
    .map((s) => s.text)
    .join(" ");
  const titles = sources
    .slice(0, 2)
    .map((s) => s.title)
    .filter(Boolean)
    .join(", ");
  return {
    question,
    answer: `${excerpts}\n\n— Sample knowledge (${titles}). Connect a local node with Ollama + FAISS for live retrieval.`,
    mode: "sample" as const,
    sources,
  };
}

export function sampleHealth() {
  return {
    ok: true,
    version: "0.1.0-web",
    mode: "sample" as const,
    ollama: { ok: false, host: process.env.DISCONNECTED_OLLAMA_HOST || "", models: [] as string[] },
    knowledge: {
      ready: true,
      dir: "sample",
      chunk_count: DEMO_CHUNKS.length,
      source_type: "sample",
      source_path: "sample/raven.txt + sample/climate.txt",
      embed_model: "sample-keyword",
      chat_model: "sample-extractive",
    },
  };
}
