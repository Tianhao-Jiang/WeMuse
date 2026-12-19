import { post, request } from "./api";
import type {
  AskRequest,
  AskResponse,
  BrandDetail,
  BrandSummary,
  EventDetail,
  FeedResponse,
  ImageParse,
  LookCard,
  LookDetail,
  Page,
  PersonDetail,
  PersonSummary,
  SearchHit,
  ScanOptions, ScanSearch, ScanResults, TaobaoProduct, WebSource,
  TopicCard,
  TopicDetail,
} from "./kb-types";

/** Frontend routes use bare slugs; the API accepts both, so strip the kind prefix for URLs. */
export function slugOf(id: string) {
  const i = id.indexOf(":");
  return i >= 0 ? id.slice(i + 1) : id;
}

const ROUTE: Record<string, string> = {
  brand: "/brands/",
  person: "/people/",
  group: "/people/",
  look: "/outfits/",
  event: "/events/",
  topic: "/topics/",
};

export function hrefFor(id: string) {
  const kind = id.slice(0, id.indexOf(":"));
  if (kind === "item") {
    const look = id.slice(id.indexOf(":") + 1).split("/")[0];
    return `/outfits/${look}`;
  }
  return (ROUTE[kind] ?? "/ask?q=") + encodeURIComponent(slugOf(id));
}

const qs = (o: Record<string, string | number | undefined | null>) => {
  const p = new URLSearchParams();
  Object.entries(o).forEach(([k, v]) => v !== undefined && v !== null && v !== "" && p.set(k, String(v)));
  const s = p.toString();
  return s ? `?${s}` : "";
};

export const kb = {
  feed: () => request<FeedResponse>("/feed"),
  ask: (body: AskRequest) => post<AskResponse>("/ask", body),
  thread: (id: string) => request<{ thread_id: string; expires_at: string; turns: { turn_id: string; query: string; as_of: string; blocks: AskResponse["blocks"] }[] }>(`/ask/threads/${id}`),
  brands: (f: { q?: string; tier?: number; scene?: string; category?: string; style_tag?: string; cursor?: string; limit?: number } = {}) =>
    request<Page<BrandSummary>>(`/brands${qs(f)}`),
  brand: (slug: string) => request<BrandDetail>(`/brands/${encodeURIComponent(slug)}`),
  people: (limit = 20) => request<Page<PersonSummary>>(`/kb/people${qs({ limit })}`),
  person: (slug: string) => request<PersonDetail>(`/people/${encodeURIComponent(slug)}`),
  event: (slug: string) => request<EventDetail>(`/kb/events/${encodeURIComponent(slug)}`),
  looks: (f: { person_id?: string; event_id?: string; brand_id?: string; topic_id?: string; limit?: number; cursor?: string } = {}) =>
    request<Page<LookCard>>(`/kb/looks${qs(f)}`),
  look: (slug: string) => request<LookDetail>(`/kb/looks/${encodeURIComponent(slug)}`),
  topics: (limit = 20) => request<Page<TopicCard>>(`/kb/topics${qs({ limit })}`),
  topic: (slug: string) => request<TopicDetail>(`/kb/topics/${encodeURIComponent(slug)}`),
  search: (q: string, limit = 8) =>
    request<{ as_of: string; data: SearchHit[] }>(`/search${qs({ q, limit })}`),
  scanOptions: (signal: AbortSignal) => request<ScanOptions>("/kb/images/options", { signal }),
  scanSearch: (id: string, body: ScanSearch, signal: AbortSignal) =>
    request<ScanResults>(`/kb/images/${id}/search`, { method: "POST", body: JSON.stringify(body), signal }),
  webSources: (id: string, body: ScanSearch, signal: AbortSignal) =>
    request<{ results: WebSource[] }>(`/kb/images/${id}/web`, { method: "POST", body: JSON.stringify(body), signal }),
  taobao: (id: string, body: ScanSearch, kind: "precise" | "broad", signal: AbortSignal) =>
    request<{ products: TaobaoProduct[] }>(`/kb/images/${id}/taobao`, {
      method: "POST", body: JSON.stringify({ ...body, kind }), signal,
    }),
  parseImage: (file: File, allowExternal: boolean, singleItem = false, signal?: AbortSignal) => {
    const fd = new FormData();
    fd.append("file", file);
    if (singleItem) fd.append("single_item", "true");
    fd.append("allow_external", allowExternal ? "true" : "false");
    return request<ImageParse>("/kb/images/parse", { method: "POST", body: fd, signal });
  },
  patchImage: (id: string, body: { version: number; items: { observation_id: string; category?: string; subcategory?: string; color_name?: string; material?: string; silhouette?: string }[] }) =>
    request<ImageParse>(`/kb/images/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
};
