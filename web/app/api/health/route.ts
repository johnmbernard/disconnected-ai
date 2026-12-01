import { backendConfigured, proxyJson } from "@/lib/backend";
import { sampleHealth } from "@/lib/demo";

export async function GET() {
  if (backendConfigured()) {
    try {
      const upstream = await proxyJson("/api/health");
      if (upstream && upstream.ok) {
        const payload = await upstream.json();
        return Response.json(payload);
      }
    } catch {
      // Fall through to sample mode.
    }
  }
  return Response.json(sampleHealth());
}
