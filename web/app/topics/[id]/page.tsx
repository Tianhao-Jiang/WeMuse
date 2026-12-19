"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { kb } from "@/lib/kb-api";
import type { TopicDetail } from "@/lib/kb-types";
import { axisLabel, formatCount, formatDate, subLabel } from "@/lib/kb-labels";
import { TopBar, Skel, Cite, Tag, SectionHead } from "@/components/v2/Bits";
import { BrandRow } from "@/components/v2/BrandBits";
import { LookTile } from "@/components/v2/LookTile";
import { Citations, citationIndex } from "@/components/v2/blocks/Citations";
import { ErrorState } from "@/components/ui/Primitives";

export default function TopicPage() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<TopicDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    kb.topic(decodeURIComponent(id)).then(setD).catch((e) => setError((e as Error).message));
  }, [id]);
  const index = useMemo(() => citationIndex(d?.citations ?? []), [d]);
  if (error) return (<><TopBar title="话题" /><div className="mt-10"><ErrorState message={error} /></div></>);
  if (!d) return (<><TopBar title="话题" /><div className="p-5"><Skel className="h-40 w-full" /></div></>);
  const t = d.topic;
  return (
    <div className="pb-12">
      <TopBar title="TREND · 话题" />
      <section className="px-5 pt-6">
        <p className="meta text-accent">{t.season ?? "TREND"}</p>
        <h1 className="cn-title mt-2 text-[32px] leading-[1.1]">{t.name}</h1>
        <p className="mt-3 text-[14.5px] leading-[1.7]">{t.summary}<Cite ids={t.citation_ids} index={index} scope="t" /></p>
        <p className="meta mt-1.5 text-mute">话题判断与穿法为编辑分析；数据信号附来源</p>
        <div className="mt-3 flex flex-wrap gap-1.5">
          {t.style_tags.map((s) => <Tag key={s}>{axisLabel(s)}</Tag>)}
        </div>
      </section>
      {t.signals.length > 0 && (
        <section className="mt-6 px-5">
          <p className="meta text-mute">SIGNALS · 信号</p>
          <ul className="mt-2 border-t border-ink">
            {t.signals.map((s) => (
              <li key={s.key} className="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-2 border-b border-hair py-2.5">
                <span className="text-[13px]">{s.platform} · {s.kind === "platform_note_count" ? "相关笔记数" : s.kind === "media_mentions" ? "媒体提及" : "搜索指数"}</span>
                <span className="font-mono text-[15px] font-semibold tnum">
                  {s.approximate ? "约 " : ""}{formatCount(s.value)}
                  <span className="ml-1 text-[10.5px] font-normal text-mute">{formatDate(s.observed_on)}</span>
                  <Cite ids={s.citation_ids} index={index} scope="t" />
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
      {d.key_items.length > 0 && (
        <section className="mt-6 px-5">
          <p className="meta text-mute">KEY ITEMS · 关键单品</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {d.key_items.map((k) => <Tag key={k.key} tone="soft">{k.label || subLabel(k.category, k.subcategory)}</Tag>)}
          </div>
        </section>
      )}
      {d.how_to.length > 0 && (
        <section className="mt-6 px-5">
          <p className="meta text-mute">HOW TO · 怎么穿才不土</p>
          <ol className="mt-2 space-y-2.5">
            {d.how_to.map((h, i) => (
              <li key={h.key} className="grid grid-cols-[24px_1fr] text-[14px] leading-relaxed">
                <span className="meta pt-[4px] text-accent">{String(i + 1).padStart(2, "0")}</span>
                <span>{h.text}</span>
              </li>
            ))}
          </ol>
        </section>
      )}
      {d.looks.length > 0 && (
        <section className="mt-8">
          <SectionHead kicker="LOOKS · 有来源的相关造型" />
          <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-5 px-5">
            {d.looks.map((l) => <LookTile key={l.id} look={l} />)}
          </div>
        </section>
      )}
      {d.brands.length > 0 && (
        <section className="mt-8">
          <SectionHead kicker="BRANDS · 可以看的牌子" />
          <div className="mt-2 border-t border-hair">
            {d.brands.map((b) => <BrandRow key={b.id} brand={b} />)}
          </div>
        </section>
      )}
      <div className="mt-8 px-5">
        <Link href={`/ask?q=${encodeURIComponent(`${t.name}怎么穿`)}`} className="flex h-11 items-center justify-center rounded-[2px] bg-ink text-[13.5px] font-semibold text-white">
          按我的情况问问怎么穿 →
        </Link>
      </div>
      <div className="mt-10"><Citations items={d.citations} scope="t" asOf={d.as_of} /></div>
    </div>
  );
}
