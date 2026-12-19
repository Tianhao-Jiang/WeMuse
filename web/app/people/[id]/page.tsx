"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { kb, slugOf } from "@/lib/kb-api";
import type { PersonDetail } from "@/lib/kb-types";
import { formatDate } from "@/lib/kb-labels";
import { TopBar, SectionHead, Skel, Cite } from "@/components/v2/Bits";
import { StyleBars } from "@/components/v2/BrandBits";
import { LookTile } from "@/components/v2/LookTile";
import { Citations, citationIndex } from "@/components/v2/blocks/Citations";
import { ErrorState } from "@/components/ui/Primitives";

const REL: Record<string, string> = { ambassador: "代言", frequent: "常穿" };
const EVT: Record<string, string> = {
  tour: "巡演", tour_stop: "巡演场次", fan_meeting: "见面会", airport: "机场", awards: "颁奖", brand_event: "品牌活动", runway: "秀场", music_video: "MV", other: "活动",
};

export default function PersonPage() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<PersonDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    kb.person(decodeURIComponent(id)).then(setD).catch((e) => setError((e as Error).message));
  }, [id]);
  const index = useMemo(() => citationIndex(d?.citations ?? []), [d]);

  if (error) return (<><TopBar title="人物" /><div className="mt-10"><ErrorState message={error} /></div></>);
  if (!d) return (<><TopBar title="人物" /><div className="space-y-3 p-5"><Skel className="h-40 w-full" /></div></>);
  const p = d.person;
  const aliases = p.aliases.map((a) => (typeof a === "string" ? a : a.value));
  const ko = aliases.find((a) => /[가-힯]/.test(a));

  return (
    <div className="pb-12">
      <TopBar title={p.entity_kind === "group" ? "GROUP" : "PERSON"} />
      <section className="relative overflow-hidden bg-night px-5 pb-6 pt-8 text-white">
        {ko && <span aria-hidden className="pointer-events-none absolute -right-3 top-2 select-none text-[86px] font-bold leading-none text-white/[0.07]">{ko}</span>}
        <p className="meta text-white/55">
          {p.group ? (
            <Link href={`/people/${encodeURIComponent(slugOf(p.group.id))}`} className="hover:underline">{p.group.label}</Link>
          ) : p.entity_kind === "group" ? "GROUP" : "SOLO"}
        </p>
        <h1 className="brandmark relative mt-2 break-words text-[48px] leading-[0.88]">{p.name}</h1>
        <p className="relative mt-2 text-[13px] text-white/75">
          {[p.name_zh, ...aliases.filter((a) => a !== p.name && a !== p.name_zh)].filter(Boolean).slice(0, 5).join(" / ")}
          <Cite ids={p.citation_ids} index={index} scope="p" onDark />
        </p>
        {p.brand_links.length > 0 && (
          <div className="relative mt-4 flex flex-wrap gap-1.5">
            {p.brand_links.map((l) => (
              <Link key={`${l.brand.id}-${l.relation}`} href={`/brands/${encodeURIComponent(slugOf(l.brand.id))}`} className="rounded-[2px] border border-white/40 px-2 py-1 text-[11.5px] font-semibold uppercase hover:bg-white hover:text-ink">
                {l.brand.label} · {REL[l.relation] ?? l.relation}
              </Link>
            ))}
          </div>
        )}
      </section>

      {d.members.length > 0 && (
        <section className="mt-5 px-5">
          <p className="meta text-mute">MEMBERS</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {d.members.map((m) => (
              <Link key={m.id} href={`/people/${encodeURIComponent(slugOf(m.id))}`} className="brandmark rounded-[2px] border border-ink px-2.5 py-1.5 text-[14px] hover:bg-ink hover:text-white">
                {m.label}
              </Link>
            ))}
          </div>
        </section>
      )}

      {Object.keys(p.style_vec).length > 0 && (
        <section className="mt-6 px-5">
          <p className="meta text-mute">STYLE · 风格向量（编辑分析）</p>
          <div className="mt-3">
            <StyleBars vec={p.style_vec} max={4} />
          </div>
        </section>
      )}

      <section className="mt-8">
        <SectionHead kicker="LOOKS · 收录造型" title={d.recent_looks.length ? `${d.recent_looks.length} 套，按时间` : undefined} />
        {d.recent_looks.length ? (
          <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-5 px-5">
            {d.recent_looks.map((l) => (
              <LookTile key={l.id} look={l} />
            ))}
          </div>
        ) : (
          <p className="px-5 pt-2 text-[13px] text-mute">还没有收录有来源的造型。</p>
        )}
      </section>

      {d.worn_brands.length > 0 && (
        <section className="mt-8 px-5">
          <p className="meta text-mute">WORN · 穿过的品牌（有来源）</p>
          <ul className="mt-2 border-t border-hair">
            {d.worn_brands.map((w) => (
              <li key={w.brand.id} className="border-b border-hair">
                <Link href={`/brands/${encodeURIComponent(slugOf(w.brand.id))}`} className="flex items-center justify-between py-2.5 hover:text-accent">
                  <span className="brandmark text-[15px]">{w.brand.label}</span>
                  <span className="meta text-mute">{w.look_count} 套<Cite ids={w.citation_ids} index={index} scope="p" /></span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      {d.recent_events.length > 0 && (
        <section className="mt-8 px-5">
          <p className="meta text-mute">EVENTS · 活动</p>
          <ul className="mt-2 border-t border-hair">
            {d.recent_events.map((e) => (
              <li key={e.id} className="border-b border-hair">
                <Link href={`/events/${encodeURIComponent(slugOf(e.id))}`} className="grid grid-cols-[minmax(0,1fr)_auto] gap-2 py-2.5 hover:text-accent">
                  <span className="min-w-0">
                    <span className="block truncate text-[13.5px] font-semibold">{e.name}</span>
                    <span className="block font-mono text-[11px] text-mute">{[formatDate(e.date_start, e.date_end), e.city].filter(Boolean).join(" · ")}</span>
                  </span>
                  <span className="meta self-center text-mute">{EVT[e.event_type] ?? e.event_type}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="mt-8 px-5">
        <Link href={`/ask?q=${encodeURIComponent(`${p.name_zh ?? p.name} 最近的穿搭`)}`} className="flex h-11 items-center justify-center rounded-[2px] bg-ink text-[13.5px] font-semibold text-white">
          问 {p.name} 最近穿了什么 →
        </Link>
      </div>
      <div className="mt-10">
        <Citations items={d.citations} scope="p" asOf={d.as_of} />
      </div>
    </div>
  );
}
