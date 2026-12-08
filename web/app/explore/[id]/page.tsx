"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Breakdown } from "@/lib/types";
import { LookCollage } from "@/components/look/LookCollage";
import { Icon } from "@/components/ui/Icon";
import { Button, ErrorState } from "@/components/ui/Primitives";

const INDICATORS: { key: keyof Breakdown["indicators"]; label: string; en: string }[] = [
  { key: "material", label: "材质面料", en: "Material" },
  { key: "color", label: "颜色", en: "Colour" },
  { key: "style", label: "风格", en: "Style" },
  { key: "scene", label: "场景", en: "Scene" },
  { key: "weather", label: "天气", en: "Weather" },
];
const KIND: Record<string, string> = { runway: "学秀场", celebrity_style: "学舞台风格", brand: "学品牌风格" };

export default function BreakdownPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [b, setB] = useState<Breakdown | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.breakdown(id).then(setB).catch((e) => setError((e as Error).message));
  }, [id]);

  if (error) return <div className="pt-16"><ErrorState message={error} /></div>;
  if (!b) return <div className="skeleton m-5 aspect-[4/5] rounded-[22px]" />;

  return (
    <article className="pb-10">
      <div className="relative">
        <div className="aspect-[4/5] w-full overflow-hidden" style={{ background: b.palette[0] }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={b.image_url} alt={b.title} className="h-full w-full object-cover" onError={(e) => ((e.target as HTMLImageElement).style.display = "none")} />
        </div>
        <button onClick={() => router.back()} aria-label="返回" className="absolute left-3 top-[max(12px,env(safe-area-inset-top))] grid h-11 w-11 place-items-center rounded-full bg-paper/85 backdrop-blur">
          <Icon name="arrow-left" size={20} />
        </button>
        <div className="absolute bottom-0 left-0 flex w-full">
          {b.palette.slice(0, 5).map((c) => <span key={c} className="h-2 flex-1" style={{ background: c }} />)}
        </div>
      </div>

      <header className="px-5 pt-6">
        <p className="eyebrow">{KIND[b.kind] ?? "拆解"} · Breakdown</p>
        <h1 className="cn-title mt-3 text-[26px] leading-snug">{b.title}</h1>
        <p className="mt-2 text-[14px] leading-relaxed text-graphite">{b.subject}</p>
      </header>

      <section className="mt-7 px-5">
        <p className="eyebrow mb-3">五个维度怎么看</p>
        <dl className="divide-y divide-hair border-y border-hair">
          {INDICATORS.map((ind, i) => (
            <div key={ind.key} className="grid grid-cols-[86px_1fr] gap-3 py-3.5">
              <dt>
                <span className="block font-mono text-[10px] text-mute">0{i + 1} {ind.en}</span>
                <span className="mt-0.5 block text-[14px] font-medium">{ind.label}</span>
              </dt>
              <dd className="text-[13px] leading-relaxed text-ink-2">{b.indicators[ind.key]}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="mt-8 px-5">
        <p className="eyebrow mb-3">怎么学</p>
        <ol className="space-y-4">
          {b.lessons.map((l, i) => (
            <li key={i} className="grid grid-cols-[34px_1fr] gap-1">
              <span className="display text-[28px] leading-none text-graphite">{i + 1}</span>
              <span className="pt-1 text-[14px] leading-relaxed">{l}</span>
            </li>
          ))}
        </ol>
      </section>

      <section className="mt-8 px-5">
        <p className="eyebrow mb-3">用平价单品学这套</p>
        <a href={`/looks/${b.look.id}`} className="block overflow-hidden rounded-[22px] border border-hair bg-card">
          <LookCollage look={b.look} numbered className="mx-auto w-[86%]" />
          <div className="border-t border-hair px-4 py-3">
            <p className="text-[14px] font-medium">{b.look.title}</p>
            <p className="mt-1 font-mono text-[11px] text-graphite">{b.look.formula}</p>
          </div>
        </a>
        <Button size="lg" className="mt-4 w-full" icon="sparkle" href={`/create?ref=${encodeURIComponent(b.image_url.match(/(ref_\d+)/)?.[1] ?? "")}`}>
          用我的风格复刻这套
        </Button>
      </section>
    </article>
  );
}
