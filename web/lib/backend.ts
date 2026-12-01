/**
 * Optional live node proxy. When DISCONNECTED_AI_API_URL is set (published
 * secret or local env), health/chat forward to that FastAPI node.
 * Otherwise the playground uses sample knowledge.
 */

const BACKEND = (process.env.DISCONNECTED_AI_API_URL || "").replace(/\/$/, "");

export function backendConfigured(): boolean {
  return Boolean(BACKEND);
}

export async function proxyJson(
  path: string,
  init?: RequestInit,
): Promise<Response | null> {
  if (!BACKEND) return null;
  const response = await fetch(`${BACKEND}${path}`, {
    ...init,
    headers: {
      "content-type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  return response;
}
