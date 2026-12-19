import { useEffect, useRef, useState } from "react";
import { kb } from "@/lib/kb-api";
import type { ScanSearch, TaobaoProduct } from "@/lib/kb-types";

export function Marketplace({ imageId, body }: { imageId: string; body: ScanSearch }) {
  const [items, setItems] = useState<TaobaoProduct[]>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const task = useRef<AbortController | null>(null);
  useEffect(() => () => task.current?.abort(), []);

  async function lookup(broad: boolean) {
    if (busy) return;
    const controller = new AbortController();
    task.current = controller;
    const timer = setTimeout(() => controller.abort("timeout"), 9000);
    setBusy(true);
    setError("");
    try {
      const res = await kb.taobao(imageId, body, broad ? "broad" : "precise", controller.signal);
      setItems(res.products);
    } catch {
      setError("暂时查不到淘宝联盟结果，仍可在下方复制搜词或跳转平台。");
    } finally {
      clearTimeout(timer);
      setBusy(false);
    }
  }

  const broaden = items?.length === 0 && (body.details.length > 0 || body.use_brand);
  return (
    <section className="my-4 border-b border-hair pb-4" aria-live="polite">
      <button className="min-h-11 w-full rounded-[2px] bg-ink text-sm font-semibold text-white disabled:opacity-60"
        onClick={() => lookup(broaden)} disabled={busy}>
        {busy ? "正在查淘宝联盟…" : broaden ? (body.use_brand ? "去掉品牌和细节再搜" : "去掉细节再搜") : "查淘宝联盟商品 →"}
      </button>
      <p className="mt-2 text-xs leading-5 text-graphite">淘宝联盟推广链接可能产生佣金。</p>
      {error ? <p className="mt-2 text-xs text-amber">{error}</p> : items?.length === 0 &&
        <p className="mt-2 text-xs">没有符合当前条件的商品。</p>}
      {items && items.length > 0 && (
        <>
          <h2 className="mt-4 text-sm font-semibold">淘宝联盟推荐</h2>
          <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-5">
            {items.map(p => (
              <a key={p.url} href={p.url} target="_blank" rel="sponsored noreferrer" className="min-w-0">
                {p.image_url &&
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={p.image_url} alt="" loading="lazy" referrerPolicy="no-referrer"
                    className="aspect-square w-full bg-paper-2 object-contain" onError={e => e.currentTarget.hidden = true} />}
                <p className="mt-1.5 line-clamp-2 break-all text-[13px]">{p.title}</p>
                <p className="mt-1 font-mono text-sm">¥{p.price_cny.toLocaleString("zh-CN")} ↗</p>
              </a>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
