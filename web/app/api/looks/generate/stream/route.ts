// Dedicated pass-through for the SSE endpoint: the generic /api rewrite may buffer or compress
// the stream, which would defeat the "formula first, collage later" reveal.
export const dynamic = "force-dynamic";
export const runtime = "nodejs";

const API_ORIGIN = process.env.WEMUSE_API_ORIGIN ?? "http://127.0.0.1:8000";

export async function POST(req: Request) {
  const headers = new Headers({ "Content-Type": "application/json", Accept: "text/event-stream" });
  const session = req.headers.get("x-wemuse-session");
  if (session) headers.set("X-WeMuse-Session", session);
  let upstream: Response;
  try {
    upstream = await fetch(`${API_ORIGIN}/api/looks/generate/stream`, {
      method: "POST",
      headers,
      body: await req.text(),
      cache: "no-store",
    });
  } catch {
    return Response.json(
      { error: { code: "offline", message: "连不上 WeMuse 服务。确认后端已在 8000 端口启动（./dev.sh）。" } },
      { status: 502 },
    );
  }
  if (!upstream.ok || !upstream.body) {
    return new Response(await upstream.text(), {
      status: upstream.status,
      headers: { "Content-Type": upstream.headers.get("content-type") ?? "application/json" },
    });
  }
  return new Response(upstream.body, {
    headers: {
      "Content-Type": "text/event-stream; charset=utf-8",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
      "X-Accel-Buffering": "no",
    },
  });
}
