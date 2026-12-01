import { backendConfigured, proxyJson } from "@/lib/backend";
import { answerDemo } from "@/lib/demo";

export async function POST(request: Request) {
  let body: { question?: string; top_k?: number };
  try {
    body = await request.json();
  } catch {
    return Response.json({ detail: "Invalid JSON body." }, { status: 400 });
  }

  const question = (body.question || "").trim();
  if (!question) {
    return Response.json({ detail: "Question is required." }, { status: 422 });
  }

  if (backendConfigured()) {
    try {
      const upstream = await proxyJson("/api/chat", {
        method: "POST",
        body: JSON.stringify({ question, top_k: body.top_k }),
      });
      if (upstream) {
        const payload = await upstream.json();
        return Response.json(payload, { status: upstream.status });
      }
    } catch (error) {
      const demo = answerDemo(question, body.top_k || 3);
      return Response.json({
        ...demo,
        answer: `${demo.answer}\n\n(Live node unavailable: ${
          error instanceof Error ? error.message : "error"
        })`,
      });
    }
  }

  return Response.json(answerDemo(question, body.top_k || 3));
}
