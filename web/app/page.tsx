"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { kb, slugOf } from "@/lib/kb-api";
import type { FeedResponse } from "@/lib/kb-types";
import { axisLabel, formatDate, sceneLabel } from "@/lib/kb-labels";
import { ErrorState } from "@/components/ui/Primitives";
import { ColorPoster } from "@/components/v2/ColorPoster";
import { GradeBadge } from "@/components/v2/Evidence";
import { LookTile } from "@/components/v2/LookTile";
import { BrandChip } from "@/components/v2/BrandBits";
import { MoreLink, SectionHead, Skel } from "@/components/v2/Bits";
import { TopicTile } from "@/components/v2/blocks/Answer";
import { Practice } from "@/components/v2/Practice";
import { Icon } from "@/components/ui/Icon";
import { AskBox } from "@/components/v2/AskBox";

function dateLine() {
  const d = new Date();
  const wk = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"][d.getDay()];
  return `${String(d.getMonth() + 1).padStart(2, "0")}.${String(d.getDate()).padStart(2, "0")} ${wk}`;
}

export default function DiscoverPage() {
  const router = useRouter();
  const [data, setData] = useState<FeedResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    kb.feed()
      .then(setData)
      .catch((e) => setError((e as Error).message));
  }, []);
  useEffect(load, [load]);

  const ask = (q: string) => router.push(`/ask?q=${encodeURIComponent(q)}`);
  // Lead with a look whose brands are actually sourced; an unattributed look makes a weak first impression.
  const hero = data ? ([data.hero, ...data.looks].find((l) => l && l.brands.length > 0) ?? data.hero ?? data.looks[0] ?? null) : null;
  const rest = (data?.looks ?? []).filter((l) => l.id !== hero?.id);

  return (
    <div className="pb-10">
      <header className="px-5 pb-4 pt-[max(18px,env(safe-area-inset-top))]">
        <div className="flex items-center justify-between">
          <span className="brandmark text-[22px]">WEMUSE.</span>
          <span className="meta text-mute">{dateLine()}</span>
        </div>
      </header>

      <nav aria-label="搭配与找款" className="mx-5 grid grid-cols-3 divide-x divide-hair border-y border-hair">
        {([
          ["/create?source=scene", "calendar", "按场合搭"],
          ["/scan?intent=style", "image", "拍照学搭配"],
          ["/scan", "camera", "拍照找款"],
        ] as const).map(([href, icon, label]) => (
          <Link key={href} href={href} className="my-2 flex min-h-14 flex-col items-center justify-center gap-1 text-[13px] font-medium hover:bg-accent-soft">
            <Icon name={icon} size={21} />{label}
          </Link>
        ))}
      </nav>
      <Suspense fallback={<div className="mx-5 mt-6 h-80 bg-paper-2" />}>
        <Practice />
      </Suspense>

      <section className="mx-5 mt-7">
        <h2 className="cn-title mb-3 text-lg">有具体的问题？</h2>
        <AskBox compact placeholder="问穿法、场合或示例品牌" onSubmit={ask} />
      </section>

      <div className="no-scrollbar mt-3 flex gap-1.5 overflow-x-auto px-5 pb-1">
        {(data?.hot_queries ?? []).map((h) => (
          <button
            key={h.query}
            onClick={() => ask(h.query)}
            className="flex min-h-10 shrink-0 items-center rounded-[2px] border border-hair bg-card px-3 text-[12px] font-medium hover:border-ink"
          >
            <span className="mr-1 text-accent">#</span>
            {h.label}
          </button>
        ))}
        {!data && !error && [0, 1, 2].map((i) => <Skel key={i} className="h-8 w-28 shrink-0" />)}
      </div>

      {error && (
        <div className="mt-8">
          <ErrorState message={error} onRetry={load} />
        </div>
      )}

      {!data && !error && (
        <div className="mt-8 space-y-3 px-5">
          <Skel className="aspect-[4/3.4] w-full" />
          <Skel className="h-5 w-2/3" />
        </div>
      )}

      {hero && (
        <section className="mt-8">
          <SectionHead kicker="ARCHIVE · 虚构造型示例" />
          <Link href={`/outfits/${encodeURIComponent(slugOf(hero.id))}`} className="group mt-2 block px-5">
            <ColorPoster
              swatches={hero.swatches}
              headline={hero.person_label}
              kicker={[formatDate(hero.date), hero.event_label].filter(Boolean).join(" · ")}
              meta={hero.brands.map((b) => b.label).join(" · ") || "品牌待证实"}
              badge={<GradeBadge grade={hero.verification} onDark />}
              size="lg"
              className="aspect-[4/3.6]"
            />
            <div className="mt-3 flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-[17px] font-bold leading-snug group-hover:underline">{hero.title}</p>
                <p className="mt-1 text-[12px] text-mute">
                  {[sceneLabel(hero.scene), ...hero.style_tags.slice(0, 2).map(axisLabel)].filter(Boolean).join(" · ")}
                </p>
              </div>
              <span className="mt-0.5 shrink-0 rounded-[2px] bg-ink px-3 py-1.5 text-[12px] font-semibold text-white">拆这套 →</span>
            </div>
          </Link>
        </section>
      )}

      {rest.length > 0 && (
        <section className="mt-10">
          <SectionHead kicker="LOOKS · 造型精选" title="示例造型" action={<MoreLink href="/outfits">全部</MoreLink>} />
          <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-5 px-5">
            {rest.slice(0, 6).map((l) => (
              <LookTile key={l.id} look={l} />
            ))}
          </div>
        </section>
      )}

      {data && data.topics.length > 0 && (
        <section className="mt-10">
          <SectionHead kicker="TRENDS · 本季话题" title="现在流行什么" action={<MoreLink href="/topics">全部</MoreLink>} />
          <div className="no-scrollbar mt-3 flex snap-x-mandatory gap-3 overflow-x-auto px-5 pb-1">
            {data.topics.map((t) => (
              <div key={t.id} className="w-[78%] shrink-0 snap-start">
                <TopicTile t={t} />
              </div>
            ))}
          </div>
        </section>
      )}

      {data && data.people.length > 0 && (
        <section className="mt-10">
          <SectionHead kicker="PEOPLE · 人物" title="按人找造型" />
          <div className="no-scrollbar mt-3 flex gap-2 overflow-x-auto px-5 pb-1">
            {[...data.people].filter((p) => p.look_count > 0).sort((a, b) => b.look_count - a.look_count).map((p) => (
              <Link
                key={p.id}
                href={`/people/${encodeURIComponent(slugOf(p.id))}`}
                className="flex h-[118px] w-[112px] shrink-0 flex-col justify-between rounded-[2px] bg-night p-3 text-white hover:bg-night-2"
              >
                <span className="meta text-white/50">{p.group?.label ?? (p.entity_kind === "group" ? "GROUP" : "SOLO")}</span>
                <span>
                  <span className={`brandmark block leading-[0.95] ${p.name.length > 8 ? "text-[13px]" : p.name.length > 6 ? "text-[15px]" : "text-[17px]"}`}>{p.name}</span>
                  {p.name_zh && <span className="mt-1 block truncate text-[11px] text-white/70">{p.name_zh}</span>}
                  <span className="meta mt-1 block text-white/50">{p.look_count} LOOKS</span>
                </span>
              </Link>
            ))}
          </div>
        </section>
      )}

      {data && data.brands.length > 0 && (
        <section className="mt-10">
          <SectionHead kicker="BRANDS · 品牌" title="示例品牌" action={<MoreLink href="/brands">品牌库</MoreLink>} />
          <div className="no-scrollbar mt-3 flex gap-2 overflow-x-auto px-5 pb-1">
            {data.brands.map((b) => (
              <BrandChip key={b.id} brand={b} />
            ))}
          </div>
        </section>
      )}

      {data && (
        <section className="mt-10 px-5">
          <p className="meta text-mute">INDEX · 库内提及</p>
          {data.trends.coverage === "ready" && data.trends.cards.length > 0 ? (
            <ol className="mt-2 border-t border-ink">
              {data.trends.cards.slice(0, 8).map((c, i) => (
                <li key={c.id} className="grid grid-cols-[28px_minmax(0,1fr)_auto] items-center border-b border-hair py-2.5">
                  <span className="meta text-mute">{String(i + 1).padStart(2, "0")}</span>
                  <span className="truncate text-[13.5px] font-semibold">{c.label}</span>
                  <span className={`meta ${c.metric.state === "rising" ? "text-accent" : "text-mute"}`}>
                    {c.metric.state === "new" ? "NEW" : c.metric.growth_pct !== null ? `${c.metric.growth_pct > 0 ? "+" : ""}${Math.round(c.metric.growth_pct)}%` : "—"}
                  </span>
                </li>
              ))}
            </ol>
          ) : (
            <p className="mt-2 border-t border-hair pt-2.5 text-[12.5px] leading-relaxed text-mute">
              示例数量较少，暂不展示趋势榜。可以从上面的穿法和话题开始。
            </p>
          )}
        </section>
      )}

      <section className="mt-10 px-5">
        <p className="meta text-mute">TOOLS · 基础工具</p>
        <div className="mt-2 grid grid-cols-3 gap-2">
          {[
            { href: "/create?source=scene", label: "选场合" },
            { href: "/muse", label: "风格名片" },
            { href: "/today", label: "今天穿什么" },
          ].map((t) => (
            <Link key={t.href} href={t.href} className="rounded-[2px] border border-hair bg-card px-3 py-3 text-[12.5px] font-semibold hover:border-ink">
              {t.label} →
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
