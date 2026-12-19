"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { kb, slugOf } from "@/lib/kb-api";
import type { LookDetail } from "@/lib/kb-types";
import { axisLabel, formatCount, formatDate, sceneLabel, subLabel } from "@/lib/kb-labels";
import { TopBar, Tag, Skel, Cite } from "@/components/v2/Bits";
import { ColorPoster, RatioBar } from "@/components/v2/ColorPoster";
import { GradeBadge } from "@/components/v2/Evidence";
import { ItemRows } from "@/components/v2/blocks/ItemRows";
import { DupeTabs } from "@/components/v2/blocks/Dupes";
import { Citations, citationIndex } from "@/components/v2/blocks/Citations";
import { ErrorState } from "@/components/ui/Primitives";

const ACTION: Record<string, string> = { keep: "保留", replace: "换成", omit: "去掉", add: "加上" };

export default function OutfitPage() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<LookDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sel, setSel] = useState<string | null>(null);
  useEffect(() => {
    kb.look(decodeURIComponent(id))
      .then((x) => {
        setD(x);
        setSel(x.dupes.find((g) => g.alternatives.length)?.item_id ?? x.items[0]?.id ?? null);
      })
      .catch((e) => setError((e as Error).message));
  }, [id]);
  const index = useMemo(() => citationIndex(d?.citations ?? []), [d]);

  if (error) return (<><TopBar title="造型" /><div className="mt-10"><ErrorState message={error} /></div></>);
  if (!d) return (<><TopBar title="造型" /><div className="space-y-3 p-5"><Skel className="aspect-[4/3.6] w-full" /><Skel className="h-5 w-2/3" /></div></>);
  const L = d.look;
  const selItem = d.items.find((i) => i.id === sel);
  const dupes = d.dupes.find((g) => g.item_id === sel);

  return (
    <div className="pb-12">
      <TopBar title="OUTFIT · 造型拆解" />
      <div className="px-5 pt-4">
        <ColorPoster
          swatches={L.swatches}
          headline={L.person_label}
          kicker={[formatDate(L.date), sceneLabel(L.scene)].filter(Boolean).join(" · ")}
          meta={L.brands.map((b) => b.label).join(" · ") || "品牌待证实"}
          badge={<GradeBadge grade={L.verification} onDark />}
          size="lg"
          className="aspect-[4/3.6]"
          lines={d.items.map((it) => [subLabel(it.category, it.subcategory), it.brand?.label ?? "品牌未公开"].join(" · "))}
        />
        <RatioBar swatches={L.swatches} className="mt-2" />
        <h1 className="cn-title mt-4 text-[23px] leading-snug">
          {L.title}
          <Cite ids={L.citation_ids} index={index} scope="o" />
        </h1>
        <div className="mt-2 flex flex-wrap gap-1.5">
          <Link href={`/people/${encodeURIComponent(slugOf(d.person.id))}`}>
            <Tag tone="ink">{d.person.label}</Tag>
          </Link>
          {L.style_tags.map((t) => (
            <Tag key={t}>{axisLabel(t)}</Tag>
          ))}
        </div>
      </div>

      {d.event && (
        <Link href={`/events/${encodeURIComponent(slugOf(d.event.id))}`} className="mx-5 mt-4 block border-l-2 border-ink bg-card px-4 py-3 hover:bg-paper-2">
          <p className="meta text-mute">EVENT</p>
          <p className="mt-1 text-[14px] font-semibold">{d.event.name}</p>
          <p className="mt-0.5 font-mono text-[11.5px] text-graphite">
            {[formatDate(d.event.date_start, d.event.date_end), d.event.city, d.event.venue].filter(Boolean).join(" · ")}
          </p>
        </Link>
      )}

      <section className="mt-7">
        <p className="meta px-5 text-mute">BREAKDOWN · 单品 {d.items.length} 件 · 点一件看平替</p>
        <div className="mt-2">
          <ItemRows items={d.items} index={index} scope="o" selected={sel} onSelect={setSel} />
        </div>
        {(d.styling_notes.length > 0 || d.metrics.length > 0) && (
          <div className="space-y-1.5 px-5 pt-3 text-[12.5px] text-graphite">
            {d.styling_notes.map((n) => (
              <p key={n.key}>
                <span className="meta mr-2 text-mute">{n.kind === "accessory_observed" ? "配饰" : n.kind === "hair" ? "发型" : "造型"}</span>
                {n.text}
                <Cite ids={n.citation_ids} index={index} scope="o" />
              </p>
            ))}
            {d.metrics.map((m) => (
              <p key={m.key}>
                <span className="meta mr-2 text-mute">{m.kind === "fancam_views" ? "直拍播放" : m.kind}</span>
                <span className="font-mono tnum">{m.approximate ? "约 " : ""}{formatCount(m.value)}</span>
                <span className="text-mute"> · 截至 {formatDate(m.observed_on)}</span>
                <Cite ids={m.citation_ids} index={index} scope="o" />
              </p>
            ))}
          </div>
        )}
      </section>

      {selItem && (
        <section className="mt-8">
          <p className="meta px-5 text-mute">DUPES · 分档平替</p>
          <h2 className="cn-title mt-1 px-5 text-[19px]">{[selItem.color, subLabel(selItem.category, selItem.subcategory)].filter(Boolean).join(" ")}</h2>
          <div className="mt-2">
            {dupes && dupes.alternatives.length ? (
              <DupeTabs key={sel} options={dupes.alternatives} index={index} scope="o" />
            ) : (
              <p className="px-5 text-[13px] text-mute">这件还没有足够的特征算平替，可以在问搭里补一句预算或场景。</p>
            )}
          </div>
        </section>
      )}

      {d.wear_it && d.wear_it.steps.length > 0 && (
        <section className="mt-8 px-5">
          <p className="meta text-mute">WEAR IT · 穿到{sceneLabel(d.wear_it.scene)}</p>
          <ol className="mt-2 space-y-2">
            {d.wear_it.steps.map((s, i) => (
              <li key={`${s.rule_id}-${i}`} className="grid grid-cols-[44px_1fr] gap-2 text-[13.5px] leading-relaxed">
                <span className="flex h-6 items-center justify-center rounded-[2px] bg-ink text-[11.5px] font-semibold text-white">{ACTION[s.action] ?? s.action}</span>
                <span>{s.text}</span>
              </li>
            ))}
          </ol>
        </section>
      )}

      <div className="mt-8 grid grid-cols-2 gap-2 px-5">
        <Link href={`/ask?q=${encodeURIComponent(`${L.person_label} ${L.title} 300 以内的平替`)}`} className="flex h-11 items-center justify-center rounded-[2px] bg-ink text-[13px] font-semibold text-white">
          压到 300 以内 →
        </Link>
        <Link href={`/ask?q=${encodeURIComponent(`把 ${L.title} 换成通勤版`)}`} className="flex h-11 items-center justify-center rounded-[2px] border border-ink text-[13px] font-semibold">
          换成通勤版 →
        </Link>
      </div>

      <div className="mt-10">
        <Citations items={d.citations} scope="o" asOf={d.as_of} />
      </div>
    </div>
  );
}
