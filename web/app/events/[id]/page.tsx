"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { kb, slugOf } from "@/lib/kb-api";
import type { EventDetail } from "@/lib/kb-types";
import { formatDate } from "@/lib/kb-labels";
import { TopBar, Skel, Cite } from "@/components/v2/Bits";
import { LookTile } from "@/components/v2/LookTile";
import { Citations, citationIndex } from "@/components/v2/blocks/Citations";
import { ErrorState } from "@/components/ui/Primitives";

export default function EventPage() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<EventDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    kb.event(decodeURIComponent(id)).then(setD).catch((e) => setError((e as Error).message));
  }, [id]);
  const index = useMemo(() => citationIndex(d?.citations ?? []), [d]);
  if (error) return (<><TopBar title="活动" /><div className="mt-10"><ErrorState message={error} /></div></>);
  if (!d) return (<><TopBar title="活动" /><div className="p-5"><Skel className="h-32 w-full" /></div></>);
  const e = d.event;
  const refs = (k: string) => e.field_refs[k]?.citation_ids ?? [];
  return (
    <div className="pb-12">
      <TopBar title="EVENT" />
      <section className="bg-night px-5 pb-6 pt-6 text-white">
        {e.parent_event && (
          <Link href={`/events/${encodeURIComponent(slugOf(e.parent_event.id))}`} className="meta text-white/60 hover:underline">
            {e.parent_event.label}
          </Link>
        )}
        <h1 className="cn-title mt-2 text-[26px] leading-tight">{e.name}<Cite ids={refs("/identity")} index={index} scope="e" onDark /></h1>
        <p className="mt-2 font-mono text-[12px] text-white/75">
          {formatDate(e.date_start, e.date_end)}<Cite ids={refs("/timing")} index={index} scope="e" onDark />
          {(e.city || e.venue) && <> · {[e.city, e.venue].filter(Boolean).join(" · ")}<Cite ids={refs("/location")} index={index} scope="e" onDark /></>}
        </p>
        {e.attendance_estimate && (
          <p className="mt-1 font-mono text-[12px] text-white/75">约 {e.attendance_estimate.toLocaleString()} 人<Cite ids={refs("/attendance_estimate")} index={index} scope="e" onDark /></p>
        )}
        <div className="mt-3 flex flex-wrap gap-1.5">
          {e.people.map((p) => (
            <Link key={p.id} href={`/people/${encodeURIComponent(slugOf(p.id))}`} className="rounded-[2px] border border-white/40 px-2 py-1 text-[11.5px] font-semibold uppercase hover:bg-white hover:text-ink">
              {p.label}
            </Link>
          ))}
        </div>
      </section>
      {d.child_events.length > 0 && (
        <section className="mt-6 px-5">
          <p className="meta text-mute">场次</p>
          <ul className="mt-2 border-t border-hair">
            {d.child_events.map((c) => (
              <li key={c.id} className="border-b border-hair">
                <Link href={`/events/${encodeURIComponent(slugOf(c.id))}`} className="flex justify-between py-2.5 text-[13.5px] hover:text-accent">
                  <span className="font-semibold">{c.city ?? c.name}</span>
                  <span className="font-mono text-[11.5px] text-mute">{formatDate(c.date_start, c.date_end)}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      <section className="mt-8 px-5">
        <p className="meta text-mute">LOOKS · 这场的造型</p>
        {d.recent_looks.length ? (
          <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-5">
            {d.recent_looks.map((l) => <LookTile key={l.id} look={l} />)}
          </div>
        ) : (
          <p className="mt-2 border-l-2 border-amber bg-card px-3 py-2.5 text-[13px] leading-relaxed">这场目前没有能核对到的服装品牌记录。我们不替你猜；有可靠来源后会补上。</p>
        )}
      </section>
      <div className="mt-10">
        <Citations items={d.citations} scope="e" asOf={d.as_of} />
      </div>
    </div>
  );
}
