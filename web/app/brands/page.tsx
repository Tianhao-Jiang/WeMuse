"use client";

import { useEffect, useMemo, useState } from "react";
import { kb } from "@/lib/kb-api";
import type { BrandSummary, StyleAxis } from "@/lib/kb-types";
import { AXIS_LABEL, TIER_LABEL } from "@/lib/kb-labels";
import { BrandRow } from "@/components/v2/BrandBits";
import { Skel } from "@/components/v2/Bits";
import { ErrorState } from "@/components/ui/Primitives";

const AXES = Object.keys(AXIS_LABEL) as StyleAxis[];

export default function BrandsPage() {
  const [q, setQ] = useState("");
  const [tier, setTier] = useState<number | null>(null);
  const [axis, setAxis] = useState<StyleAxis | null>(null);
  const [data, setData] = useState<BrandSummary[] | null>(null);
  const [cursor, setCursor] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setError(null);
      kb.brands({ q: q.trim() || undefined, tier: tier ?? undefined, style_tag: axis ?? undefined, limit: 50 })
        .then((p) => {
          setData(p.data);
          setCursor(p.next_cursor);
        })
        .catch((e) => setError((e as Error).message));
    }, 180);
    return () => clearTimeout(t);
  }, [q, tier, axis]);

  const more = async () => {
    if (!cursor) return;
    const p = await kb.brands({ q: q.trim() || undefined, tier: tier ?? undefined, style_tag: axis ?? undefined, cursor, limit: 50 });
    setData((d) => [...(d ?? []), ...p.data]);
    setCursor(p.next_cursor);
  };

  const count = useMemo(() => data?.length ?? 0, [data]);

  return (
    <div className="pb-10">
      <header className="px-5 pb-3 pt-[max(18px,env(safe-area-inset-top))]">
        <p className="meta text-mute">BRAND INDEX · 品牌库</p>
        <h1 className="cn-title mt-2 text-[26px]">每个牌子的风格坐标</h1>
        <p className="mt-1.5 text-[12.5px] text-graphite">这里用虚构品牌演示剪裁、场合和价位之间的关系。</p>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="搜示例品牌，如「砚灰」"
          className="mt-4 h-11 w-full rounded-[2px] border border-ink bg-card px-3 text-[14px] outline-none placeholder:text-faint"
        />
      </header>
      <div className="relative">
      <div className="no-scrollbar flex gap-1.5 overflow-x-auto px-5 pb-2">
        {[1, 2, 3, 4, 5].map((t) => (
          <button
            key={t}
            onClick={() => setTier(tier === t ? null : t)}
            className={`shrink-0 rounded-[2px] border px-2.5 py-1 text-[12px] font-medium ${tier === t ? "border-ink bg-ink text-white" : "border-hair bg-card"}`}
          >
            T{t} {TIER_LABEL[t]}
          </button>
        ))}
      </div>
      <div className="no-scrollbar flex gap-1.5 overflow-x-auto px-5 pb-3">
        {AXES.map((a) => (
          <button
            key={a}
            onClick={() => setAxis(axis === a ? null : a)}
            className={`shrink-0 rounded-[2px] border px-2.5 py-1 text-[12px] ${axis === a ? "border-accent bg-accent text-white" : "border-hair bg-card text-graphite"}`}
          >
            {AXIS_LABEL[a]}
          </button>
        ))}
      </div>
      {/* Fade hints that the filter rows scroll sideways. */}
      <div className="pointer-events-none absolute inset-y-0 right-0 w-10 bg-gradient-to-l from-paper to-transparent" />
      </div>
      <p className="meta border-b border-ink px-5 pb-2 text-mute">{data ? `${count}${cursor ? "+" : ""} 个品牌` : "载入中"}</p>
      {error && (
        <div className="mt-6">
          <ErrorState message={error} />
        </div>
      )}
      {!data && !error && (
        <div className="space-y-3 px-5 pt-4">
          {[0, 1, 2, 3, 4].map((i) => (
            <Skel key={i} className="h-14 w-full" />
          ))}
        </div>
      )}
      {data?.map((b) => <BrandRow key={b.id} brand={b} />)}
      {data && !data.length && <p className="px-5 py-8 text-center text-[13px] text-mute">库里还没有这个牌子。可以在问搭里直接问，我们会说清楚有没有记录。</p>}
      {cursor && (
        <div className="px-5 pt-4">
          <button onClick={more} className="h-10 w-full rounded-[2px] border border-ink text-[13px] font-semibold">
            再看 50 个
          </button>
        </div>
      )}
    </div>
  );
}
