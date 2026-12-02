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
    title: "Kiwix offline encyclopedia",
    path: "sample/kiwix.txt",
    chunk_index: 0,
    text: "Kiwix is offline reader software for ZIM archives. A ZIM file packages compressed encyclopedia articles so they can be searched without an internet connection — useful in DDIL and field environments.",
  },
  {
    id: 1,
    title: "ZIM climate snapshot",
    path: "sample/kiwix.txt",
    chunk_index: 1,
    text: "Disconnected AI's Kiwix PoC ingests a climate-themed ZIM into a local FAISS index under the kiwix data directory. Sample mode here is only a small stand-in encyclopedia excerpt for UI testing before that ingest exists.",
  },
  {
    id: 2,
    title: "100-year flood",
    path: "sample/climate.txt",
    chunk_index: 0,
    text: "A 100-year flood is a flood event that has a 1% chance of being equaled or exceeded in any given year. The term describes probability, not a schedule — such floods can occur more than once in a century.",
  },
  {
    id: 3,
    title: "100% renewable energy",
    path: "sample/climate.txt",
    chunk_index: 1,
    text: "100% renewable energy means electricity and other energy services are supplied entirely from renewable sources such as wind, solar, hydro, and geothermal, without fossil fuels for that energy mix.",
  },
  {
    id: 4,
    title: "1808 mystery eruption",
    path: "sample/climate.txt",
    chunk_index: 2,
    text: "The 1808 mystery eruption refers to a large volcanic eruption inferred from ice-core sulfate and historical haze reports. Its exact volcano remains uncertain; candidates have been proposed in the southwest Pacific.",
  },
  {
    id: 5,
    title: "Greenhouse effect",
    path: "sample/climate.txt",
    chunk_index: 3,
    text: "The greenhouse effect is the warming of a planet's surface caused by atmospheric gases that trap outgoing infrared radiation. Water vapor, carbon dioxide, and methane are major greenhouse gases on Earth.",
  },
  {
    id: 6,
    title: "Albedo",
    path: "sample/climate.txt",
    chunk_index: 4,
    text: "Albedo is the fraction of incoming sunlight reflected by a surface. Fresh snow has high albedo; dark ocean water has low albedo. Changes in ice cover therefore affect Earth's energy balance.",
  },
];

const META_PATTERNS = [
  /\b(what(?:'s|s| is)|describe|show|summarize|list|tell me about|tell me)\b.{0,40}\b(?:your |the |this |our )?(?:current |active |loaded |ingested )?(knowledge\s*base|kb|corpus|index)\b/i,
  /\b(?:current |active |loaded |ingested )?(knowledge\s*base|kb|corpus)\b.{0,40}\b(status|summary|currently|current|loaded|ingested|contain|using|have|is)\b/i,
  /\b(current|active|loaded|ingested)\s+(knowledge\s*base|kb|corpus)\b/i,
  /\bhow many (chunks|documents|articles|sources)\b/i,
  /\bwhat (mode|source|sources)\b.{0,40}\b(knowledge|running|using|are you)\b/i,
  /\b(are you|you(?:'re| are)) (in )?(sample|live|demo) mode\b/i,
  /\bknowledge\s*base\s+(status|summary|info|information)\b/i,
  /\b(which|what)\s+(kb|corpus|zim|index)\b/i,
];

export function isKbMetaQuestion(question: string): boolean {
  const text = (question || "").trim();
  if (!text) return false;
  const normalized = text
    .replace(/\u2019/g, "'")
    .replace(/\u2018/g, "'")
    .replace(/\u201c/g, '"')
    .replace(/\u201d/g, '"');
  return META_PATTERNS.some((pattern) => pattern.test(normalized));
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
    `Sample mode uses a small Kiwix/climate-themed demo corpus (${DEMO_CHUNKS.length} chunks), not an ingested Kiwix ZIM.`,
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
      source_path: "sample/kiwix.txt + sample/climate.txt",
      titles: DEMO_CHUNKS.map((chunk) => chunk.title),
      embed_model: "sample-keyword",
      chat_model: "sample-extractive",
    },
  };
}
