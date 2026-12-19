import { useEffect, useRef, useState } from "react";
import { Icon } from "@/components/ui/Icon";
import { kb } from "@/lib/kb-api";
import type { ScanSearch, WebSource } from "@/lib/kb-types";

export function WebSources({ imageId, body }: { imageId: string; body: ScanSearch }) {
  const [items, setItems] = useState<WebSource[]>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const task = useRef<AbortController | null>(null);
  useEffect(() => () => task.current?.abort(), []);

  async function lookup() {
    if (busy) return;
    const controller = new AbortController();
    task.current = controller;
    setBusy(true);
    setError("");
    setItems(undefined);
    const timer = setTimeout(() => controller.abort(), 28000);
    try {
      const res = await kb.webSources(imageId, body, controller.signal);
      setItems(res.results);
    } catch (e) {
      setError(controller.signal.aborted ? "检索超时，可重试或带搜词去平台查。" : (e as Error).message);
    } finally {
      clearTimeout(timer);
      setBusy(false);
    }
  }

  return (
    <div aria-live="polite" className="mt-2">
      <button disabled={busy} onClick={lookup}
        className="flex min-h-12 w-full items-center justify-center gap-2 rounded-[2px] border border-ink text-sm font-semibold text-ink hover:bg-ink hover:text-white active:bg-ink active:text-white disabled:opacity-60">
        {busy ? "正在查找商品页面…" : items ? "重新检索" : body.use_brand ? "联网找出处 · 看网页线索" : "联网找相似款 · 看网页线索"}
        {!busy && <Icon name="arrow-right" size={18} strokeWidth={1.6} />}
      </button>
      {error && <p className="mt-2 text-xs text-amber">{error}</p>}
      {items?.length === 0 && <p className="py-3 text-sm">试试保留颜色和款式，去掉一两个细节再搜。</p>}
      {!!items?.length && <>
        <h2 className="cn-title mt-5 border-b border-ink pb-2 text-lg">网页参考 <span className="meta text-graphite"> / {items.length}</span></h2>
        {items.map((p, i) => <a key={p.url} href={p.url} target="_blank" rel="noreferrer"
          className="flex gap-3 border-b border-hair py-4">
          {p.thumbnail ?
            // eslint-disable-next-line @next/next/no-img-element
            <img src={p.thumbnail} alt="" loading="lazy" referrerPolicy="no-referrer"
              className="h-28 w-20 shrink-0 bg-white object-contain" onError={e => e.currentTarget.hidden = true} />
            : <span className="meta pt-0.5 text-graphite">0{i+1}</span>}
          <span className="min-w-0 flex-1 break-words">
            <span className="meta break-all text-graphite">{p.domain} ↗</span>
            <span className="mt-1 line-clamp-3 text-[14px] font-semibold">{p.title}</span>
            {!!p.matches.length && <span className="mt-2 block text-xs text-graphite">标题匹配 · {p.matches.join(" / ")}</span>}
          </span>
        </a>)}
      </>}
    </div>
  );
}
