"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { kb, slugOf } from "@/lib/kb-api";
import type { BrandDetail } from "@/lib/kb-types";
import { CATEGORY_LABEL, countryLabel, formatCnyBand, sceneLabel, TIER_LABEL } from "@/lib/kb-labels";
import { TopBar, SectionHead, Tag, Skel, Cite, CopyChip } from "@/components/v2/Bits";
import { BrandRow, StyleBars, TierPips } from "@/components/v2/BrandBits";
import { LookTile } from "@/components/v2/LookTile";
import { TopicTile } from "@/components/v2/blocks/Answer";
import { Citations, citationIndex } from "@/components/v2/blocks/Citations";
import { ErrorState } from "@/components/ui/Primitives";

const FIT: Record<string, string> = {
  petite_friendly: "小个子友好",
  oversized: "偏宽松",
  slim_small: "版型偏小",
  tall_euro: "欧版偏长",
  curvy_friendly: "微胖友好",
};
const BUY: Record<string, string> = { easy_cn: "国内易买", buyer_shop: "买手店", cross_border: "需海淘" };
const REL: Record<string, string> = { ambassador: "代言人", frequent: "常穿", worn: "穿过" };

export default function BrandPage() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<BrandDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    kb.brand(decodeURIComponent(id)).then(setD).catch((e) => setError((e as Error).message));
  }, [id]);
  const index = useMemo(() => citationIndex(d?.citations ?? []), [d]);

  if (error) return (<><TopBar title="品牌" /><div className="mt-10"><ErrorState message={error} /></div></>);
  if (!d) return (<><TopBar title="品牌" /><div className="space-y-3 p-5"><Skel className="h-40 w-full" /><Skel className="h-5 w-1/2" /></div></>);
  const b = d.brand;
  const aliases = b.aliases.map((a) => (typeof a === "string" ? a : a.value)).filter((a) => a !== b.name && a !== b.name_zh);

  return (
    <div className="pb-12">
      <TopBar title="BRAND INDEX" />
      <section className="bg-night px-5 pb-6 pt-6 text-white">
        <p className="meta text-white/55">{[countryLabel(b.country), b.tier ? `T${b.tier} ${TIER_LABEL[b.tier]}` : null].filter(Boolean).join(" · ")}</p>
        <h1 className="brandmark mt-2 break-words text-[44px] leading-[0.9]">{b.name}</h1>
        <p className="mt-2 text-[13px] text-white/75">{[b.name_zh, ...aliases.slice(0, 3)].filter(Boolean).join(" / ")}</p>
        <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2">
          <TierPips tier={b.tier} onDark />
          {b.price_band_cny && <span className="font-mono text-[13px] tnum">{formatCnyBand(b.price_band_cny)}</span>}
          {b.buy_difficulty_cn && <span className="meta text-white/70">{BUY[b.buy_difficulty_cn] ?? b.buy_difficulty_cn}</span>}
        </div>
        {b.palette.length > 0 && (
          <div className="mt-4 flex h-3 overflow-hidden">
            {b.palette.map((h) => (
              <span key={h} className="flex-1" style={{ background: h }} />
            ))}
          </div>
        )}
      </section>

      {b.blurb && (
        <p className="px-5 pt-5 text-[14.5px] leading-[1.7]">
          {b.blurb}
          <Cite ids={b.field_refs["/identity"]?.citation_ids ?? b.citation_ids} index={index} scope="b" />
        </p>
      )}
      <p className="meta px-5 pt-2 text-mute">定位、向量、价位带为编辑分析</p>

      <section className="mt-6 px-5">
        <p className="meta text-mute">STYLE VECTOR · 风格向量</p>
        <div className="mt-3">
          <StyleBars vec={b.style_vec} />
        </div>
      </section>

      <section className="mt-6 grid grid-cols-2 gap-4 px-5">
        <div>
          <p className="meta text-mute">强项品类</p>
          <div className="mt-1.5 flex flex-wrap gap-1">
            {b.categories.map((c) => (
              <Tag key={c}>{CATEGORY_LABEL[c] ?? c}</Tag>
            ))}
          </div>
        </div>
        <div>
          <p className="meta text-mute">适合场景</p>
          <div className="mt-1.5 flex flex-wrap gap-1">
            {b.scene_tags.map((s) => (
              <Tag key={s} tone="soft">{sceneLabel(s)}</Tag>
            ))}
          </div>
        </div>
        {b.fit_profile.length > 0 && (
          <div className="col-span-2">
            <p className="meta text-mute">版型提醒</p>
            <p className="mt-1 text-[13px]">{b.fit_profile.map((f) => FIT[f] ?? f).join(" · ")}</p>
          </div>
        )}
        {b.signature_items.length > 0 && (
          <div className="col-span-2">
            <p className="meta text-mute">代表单品</p>
            <p className="mt-1 text-[13px]">{b.signature_items.map((s) => s.label).join(" · ")}</p>
          </div>
        )}
      </section>

      {(b.channels_cn.length > 0 || b.search_keywords_cn.length > 0) && (
        <section className="mt-6 px-5">
          <p className="meta text-mute">去哪买</p>
          <ul className="mt-1.5 space-y-1.5">
            {b.channels_cn.map((c) => (
              <li key={c.key} className="text-[13px]">
                {c.url ? (
                  <a href={c.url} target="_blank" rel="noreferrer" className="font-medium underline underline-offset-4 hover:text-accent">
                    {c.label} ↗
                  </a>
                ) : (
                  <span className="font-medium">{c.label}</span>
                )}
              </li>
            ))}
          </ul>
          {b.search_keywords_cn.length > 0 && (
            <div className="mt-2.5 space-y-1.5">
              {b.search_keywords_cn.slice(0, 3).map((k) => (
                <CopyChip key={k} text={k} label="搜词" />
              ))}
            </div>
          )}
        </section>
      )}

      {d.people.length > 0 && (
        <section className="mt-8">
          <SectionHead kicker="PEOPLE · 谁在穿" />
          <ul className="mt-2 border-t border-hair">
            {d.people.map((p) => (
              <li key={`${p.person.id}-${p.relation}`} className="border-b border-hair">
                <Link href={`/people/${encodeURIComponent(slugOf(p.person.id))}`} className="flex items-center justify-between px-5 py-3 hover:bg-card">
                  <span className="brandmark text-[16px]">{p.person.label}</span>
                  <span className="text-[12px] text-mute">
                    {REL[p.relation] ?? p.relation}
                    <Cite ids={p.citation_ids} index={index} scope="b" />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      {d.look_samples.length > 0 && (
        <section className="mt-8">
          <SectionHead kicker="LOOKS · 收录造型" />
          <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-5 px-5">
            {d.look_samples.slice(0, 4).map((l) => (
              <LookTile key={l.id} look={l} />
            ))}
          </div>
        </section>
      )}

      {d.peers.length > 0 && (
        <section className="mt-8">
          <SectionHead kicker="PEERS · 同档相近" />
          <div className="mt-2 border-t border-hair">
            {d.peers.slice(0, 6).map((m) => (
              <BrandRow key={m.brand.id} brand={m.brand} right={m.score !== null ? <span className="meta text-mute">相似 {Math.round(m.score * 100)}%</span> : undefined} />
            ))}
          </div>
        </section>
      )}

      {d.dupe_brands.length > 0 && (
        <section className="mt-8">
          <SectionHead kicker="DUPES · 更平价的替代" title="同风格，价位低一到两档" />
          <div className="mt-2 border-t border-hair">
            {d.dupe_brands.slice(0, 6).map((m) => (
              <BrandRow key={m.brand.id} brand={m.brand} />
            ))}
          </div>
        </section>
      )}

      {d.topics.length > 0 && (
        <section className="mt-8 space-y-2 px-5">
          <p className="meta text-mute">相关话题</p>
          {d.topics.map((t) => (
            <TopicTile key={t.id} t={t} compact />
          ))}
        </section>
      )}

      <div className="mt-8 px-5">
        <Link href={`/ask?q=${encodeURIComponent(`${b.name} 是什么风格，有什么平替`)}`} className="flex h-11 items-center justify-center rounded-[2px] bg-ink text-[13.5px] font-semibold text-white">
          问问 {b.name} 怎么穿、怎么替 →
        </Link>
      </div>

      <div className="mt-10">
        <Citations items={d.citations} scope="b" asOf={d.as_of} />
      </div>
    </div>
  );
}
