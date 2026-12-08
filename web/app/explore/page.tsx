"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { ExploreResponse, Look } from "@/lib/types";
import { STYLE_BY_KEY } from "@/lib/taxonomy";
import { LookCollage } from "@/components/look/LookCollage";
import { ErrorState, PageHeader } from "@/components/ui/Primitives";

type Tab = "picks" | "hot" | "learn";
const TABS: { key: Tab; label: string; en: string }[] = [
  { key: "picks", label: "编辑周选", en: "Editor" },
  { key: "hot", label: "72h 热榜", en: "Trending" },
  { key: "learn", label: "学秀场", en: "Breakdown" },
];
const KIND: Record<string, string> = { runway: "秀场", celebrity_style: "舞台风格", brand: "品牌风格" };

// Each series ships four looks a week, one per editorial role (product spec §2).
const ROLES = ["经典", "当季改编", "跨风格", "边界案例"];

function weekLabel(w: string | number) {
  const m = String(w).match(/W?(\d+)$/);
  return m ? `第 ${Number(m[1])} 周` : String(w);
}

function LookTile({ look, index }: { look: Look; index: number }) {
  return (
    <Link href={`/looks/${look.id}`} className="group block">
      <div className="overflow-hidden rounded-2xl border border-hair bg-card transition-shadow group-hover:shadow-[0_14px_30px_-20px_rgba(20,20,20,0.5)]">
        <LookCollage look={look} showPalette={false} showLock={false} className="mx-auto w-[92%]" />
        <div className="border-t border-hair px-3 py-2.5">
          <p className="eyebrow text-[9.5px]" style={{ color: index === 3 ? "var(--lacquer)" : undefined }}>
            {String(index + 1).padStart(2, "0")} · {ROLES[index % ROLES.length]}
          </p>
          <p className="mt-0.5 line-clamp-1 text-[13px] font-medium">{look.title}</p>
        </div>
      </div>
    </Link>
  );
}

export default function ExplorePage() {
  const [tab, setTab] = useState<Tab>("picks");
  const [data, setData] = useState<ExploreResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => {
    setError(null);
    api.explore().then(setData).catch((e) => setError((e as Error).message));
  };
  useEffect(load, []);

  return (
    <div className="pb-8">
      <PageHeader overline="No.03 — 探索 · 公开精选" title="探索" en="Explore">
        <p className="mt-3 text-[13.5px] leading-relaxed text-graphite">
          两个常青系列每周各 4 套：经典、当季改编、跨风格、边界案例。热榜按近 72 小时的收藏、跟穿和有依据的点评排序。
        </p>
      </PageHeader>

      <div role="tablist" className="sticky top-0 z-20 flex gap-5 border-b border-hair bg-paper/92 px-5 backdrop-blur-md">
        {TABS.map((t) => (
          <button key={t.key} role="tab" aria-selected={tab === t.key} onClick={() => setTab(t.key)} className={`relative h-11 text-[14px] transition-colors ${tab === t.key ? "font-medium text-ink" : "text-graphite"}`}>
            {t.label}
            {tab === t.key && <motion.span layoutId="explore-tab" className="absolute inset-x-0 -bottom-px h-[2px] bg-ink" />}
          </button>
        ))}
      </div>

      {error && (
        <div className="pt-8">
          <ErrorState message={error} onRetry={load} />
        </div>
      )}
      {!data && !error && (
        <div className="grid grid-cols-2 gap-3 px-5 pt-6">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="skeleton aspect-[4/5.6] rounded-2xl" />
          ))}
        </div>
      )}

      {data && tab === "picks" && (
        <div className="space-y-10 pt-6">
          {data.series.map((s) => (
            <section key={s.key}>
              <div className="flex items-end justify-between px-5">
                <div>
                  <p className="eyebrow">
                    系列 · {weekLabel(s.week)} · 公约 {s.charter_version}
                  </p>
                  <h2 className="mt-1.5 flex items-baseline gap-2">
                    <span className="cn-title text-[22px]">{s.label}</span>
                    <span className="display text-[19px] italic text-graphite">{STYLE_BY_KEY[s.key]?.en}</span>
                  </h2>
                </div>
                <div className="flex overflow-hidden rounded-full">
                  {STYLE_BY_KEY[s.key]?.swatch.map((c) => <span key={c} className="h-3 w-3" style={{ background: c }} />)}
                </div>
              </div>
              <div className="mt-4 grid grid-cols-2 gap-3 px-5">
                {s.looks.map((l, i) => (
                  <LookTile key={l.id} look={l} index={i} />
                ))}
              </div>
            </section>
          ))}
        </div>
      )}

      {data && tab === "hot" && (
        <ol className="divide-y divide-hair px-5 pt-2">
          {data.hot_72h.map((h) => (
            <li key={h.look.id}>
              <Link href={`/looks/${h.look.id}`} className="flex items-center gap-4 py-4">
                <span className="display w-9 text-[38px] leading-none tnum">{h.rank}</span>
                <span className="w-20 shrink-0 overflow-hidden rounded-xl border border-hair bg-card">
                  <LookCollage look={h.look} showPalette={false} showLock={false} />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="line-clamp-2 text-[14px] font-medium leading-snug">{h.look.title}</span>
                  <span className="mt-1 block text-[11.5px] text-graphite">{h.look.target_style.label}</span>
                  <span className="mt-2 flex gap-3 font-mono text-[10.5px] text-graphite tnum">
                    <span>收藏 {h.saves}</span>
                    <span>跟穿 {h.remixes}</span>
                    <span>有据点评 {h.grounded_critiques}</span>
                  </span>
                </span>
              </Link>
            </li>
          ))}
          <li className="py-4 text-center text-[12px] text-mute">完整社区的跟穿与锐评需解锁 · 见「我的 · 社区资格」</li>
        </ol>
      )}

      {data && tab === "learn" && (
        <div className="space-y-4 px-5 pt-6">
          {data.breakdowns.map((b, i) => (
            <Link key={b.id} href={`/explore/${b.id}`} className="group block overflow-hidden rounded-[22px] border border-hair bg-card">
              <div className="relative aspect-[16/10] overflow-hidden" style={{ background: b.palette[0] }}>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={b.image_url} alt={b.title} className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-[1.03]" onError={(e) => ((e.target as HTMLImageElement).style.display = "none")} />
                <span className="absolute left-3 top-3 rounded-full bg-paper/90 px-2.5 py-0.5 text-[11px] backdrop-blur">{KIND[b.kind] ?? b.kind}</span>
                <span className="display absolute bottom-2 right-3 text-[40px] leading-none text-paper drop-shadow">{String(i + 1).padStart(2, "0")}</span>
              </div>
              <div className="px-4 py-3.5">
                <h3 className="cn-title text-[18px] leading-snug">{b.title}</h3>
                <p className="mt-1 text-[12.5px] text-graphite">{b.subject}</p>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
