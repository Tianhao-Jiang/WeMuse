import type {
  Alternative,
  Breakdown,
  Charter,
  ExploreResponse,
  GenerateRequest,
  GenerateResponse,
  InteractionType,
  Look,
  Memory,
  MemoryScope,
  ModifyResponse,
  MuseCard,
  ParsedReference,
  Progress,
  Reference,
  SavedState,
  Slot,
  StyleCard,
  StyleMix,
  TodayResponse,
  Vote,
} from "./types";

const SESSION_KEY = "wemuse.session";

export function getSessionId(): string {
  if (typeof window === "undefined") return "ssr";
  try {
    let id = window.localStorage.getItem(SESSION_KEY);
    if (!id) {
      id = crypto.randomUUID();
      window.localStorage.setItem(SESSION_KEY, id);
    }
    return id;
  } catch {
    return "ephemeral";
  }
}

export class ApiError extends Error {
  code: string;
  status: number;
  constructor(code: string, message: string, status: number) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("X-WeMuse-Session", getSessionId());
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  let res: Response;
  try {
    res = await fetch(`/api${path}`, { ...init, headers, cache: "no-store" });
  } catch {
    throw new ApiError("offline", "连不上 WeMuse 服务。确认后端已在 8000 端口启动（./dev.sh）。", 0);
  }
  if (!res.ok) {
    let code = "http_" + res.status;
    let message = res.status >= 500 ? "服务开了个小差，稍后再试。" : "请求没有成功。";
    try {
      const body = await res.json();
      if (body?.error) {
        code = body.error.code ?? code;
        message = body.error.message ?? message;
      } else if (typeof body?.detail === "string") {
        message = body.detail;
      } else if (body?.detail?.message) {
        code = body.detail.code ?? code;
        message = body.detail.message;
      }
    } catch {
      /* non-JSON error body */
    }
    if (res.status === 502 || res.status === 503 || res.status === 504 || res.status === 500) {
      if (code.startsWith("http_")) {
        message = "连不上 WeMuse 服务。确认后端已在 8000 端口启动（./dev.sh）。";
        code = "offline";
      }
    }
    throw new ApiError(code, message, res.status);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const post = <T>(path: string, body?: unknown) =>
  request<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });

export type StreamHandlers = {
  onParsed?: (data: unknown) => void;
  onFormula?: (data: { tier: string; formula: string }) => void;
  onLook?: (look: Look) => void;
  onDone?: (data: { task_id: string; elapsed_ms: number }) => void;
};

/** SSE over fetch (EventSource can't POST). Falls back to the blocking endpoint if streaming fails. */
async function generateStream(body: GenerateRequest, h: StreamHandlers, signal?: AbortSignal) {
  let res: Response | null = null;
  try {
    res = await fetch("/api/looks/generate/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-WeMuse-Session": getSessionId() },
      body: JSON.stringify(body),
      signal,
    });
  } catch (e) {
    if ((e as Error).name === "AbortError") return;
    res = null;
  }
  if (!res || !res.ok || !res.body) {
    const out = await post<GenerateResponse>("/looks/generate", body);
    out.formulas.forEach((f, i) => h.onFormula?.({ tier: out.looks[i]?.tier ?? "safe", formula: f }));
    out.looks.forEach((l) => h.onLook?.(l));
    h.onDone?.({ task_id: out.task_id, elapsed_ms: out.model.elapsed_ms });
    return;
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    let idx: number;
    while ((idx = buf.indexOf("\n\n")) !== -1) {
      const raw = buf.slice(0, idx);
      buf = buf.slice(idx + 2);
      let event = "message";
      const data: string[] = [];
      for (const line of raw.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
      }
      if (!data.length) continue;
      let payload: unknown;
      try {
        payload = JSON.parse(data.join("\n"));
      } catch {
        continue;
      }
      if (event === "parsed") h.onParsed?.(payload);
      else if (event === "formula") h.onFormula?.(payload as { tier: string; formula: string });
      else if (event === "look") h.onLook?.(payload as Look);
      else if (event === "done") h.onDone?.(payload as { task_id: string; elapsed_ms: number });
      else if (event === "error") {
        const p = payload as { code?: string; message?: string };
        throw new ApiError(p.code ?? "stream", p.message ?? "生成中断了，再试一次。", 500);
      }
    }
  }
}

export const api = {
  health: () => request<{ ok: boolean; engine: string; version: string }>("/health"),
  references: () => request<Reference[]>("/references"),
  parseReference: (input: { file?: File; reference_id?: string }) => {
    if (input.file) {
      const fd = new FormData();
      fd.append("file", input.file);
      return request<ParsedReference>("/references/parse", { method: "POST", body: fd });
    }
    return post<ParsedReference>("/references/parse", { reference_id: input.reference_id });
  },
  generate: (body: GenerateRequest) => post<GenerateResponse>("/looks/generate", body),
  generateStream,
  look: (id: string) => request<Look>(`/looks/${id}`),
  alternatives: (id: string, slot: Slot) =>
    request<Alternative[] | { alternatives: Alternative[] }>(`/looks/${id}/alternatives?slot=${slot}`).then((r) =>
      Array.isArray(r) ? r : r.alternatives,
    ),
  swap: (id: string, slot: Slot, item_id: string) => post<Look>(`/looks/${id}/swap`, { slot, item_id }),
  lock: (id: string, item_id: string, locked: boolean) => post<Look>(`/looks/${id}/lock`, { item_id, locked }),
  modify: (id: string, instruction: string) => post<ModifyResponse>(`/looks/${id}/modify`, { instruction }),
  interact: (look_id: string, type: InteractionType, note?: string) =>
    post<{ ok: boolean; saved_state: SavedState[] | SavedState | null }>("/interactions", { look_id, type, note }),
  myLooks: (state: SavedState) =>
    request<Look[] | { looks: Look[] }>(`/me/looks?state=${state}`).then((r) => (Array.isArray(r) ? r : r.looks)),
  museDeck: () =>
    request<MuseCard[] | { cards: MuseCard[] }>("/muse/deck").then((r) => (Array.isArray(r) ? r : r.cards)),
  museCard: (votes: { card_id: string; vote: Vote }[], slider_mix?: StyleMix) =>
    post<StyleCard>("/muse/card", { votes, slider_mix }),
  getStyleCard: () => request<StyleCard | null>("/me/style-card"),
  putStyleCard: (card: StyleCard) =>
    request<StyleCard>("/me/style-card", { method: "PUT", body: JSON.stringify(card) }),
  memories: () =>
    request<Memory[] | { memories: Memory[] }>("/me/memories").then((r) => (Array.isArray(r) ? r : r.memories)),
  addMemory: (text: string) => post<Memory>("/me/memories", { text }),
  patchMemory: (id: string, patch: { scope?: MemoryScope; active?: boolean }) =>
    request<Memory>(`/me/memories/${id}`, { method: "PATCH", body: JSON.stringify(patch) }),
  deleteMemory: (id: string) => request<void>(`/me/memories/${id}`, { method: "DELETE" }),
  today: (seed = 0) => request<TodayResponse>(`/today?city=Beijing&seed=${seed}`),
  explore: () => request<ExploreResponse>("/explore"),
  breakdown: (id: string) => request<Breakdown>(`/explore/breakdowns/${id}`),
  progress: () => request<Progress>("/me/progress"),
  charters: () =>
    request<Charter[] | { charters: Charter[] }>("/charters").then((r) => (Array.isArray(r) ? r : r.charters)),
};
