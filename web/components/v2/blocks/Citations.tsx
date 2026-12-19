"use client";

import { flushSync } from "react-dom";
import { useEffect, useRef, useState } from "react";
import type { Citation } from "@/lib/kb-types";
import { formatDate } from "@/lib/kb-labels";
import { GradeBadge } from "../Evidence";

/** Numbered source list. Numbers match the [n] markers rendered by <Cite/> with the same scope. */
export function Citations({ items, scope, asOf }: { items: Citation[]; scope: string; asOf?: string }) {
  const [all, setAll] = useState(false);
  const listRef = useRef<HTMLOListElement>(null);
  useEffect(() => {
    const list = listRef.current;
    if (!list) return;
    // Cite dispatches this on a collapsed row; render it synchronously so the scroll that follows has a box to land on.
    const reveal = () => flushSync(() => setAll(true));
    list.addEventListener("wemuse:reveal-source", reveal);
    return () => list.removeEventListener("wemuse:reveal-source", reveal);
  }, []);
  if (!items.length) return null;
  // Merge visually by source: one row per source, all its citation numbers listed.
  const rows: { c: Citation; nums: number[] }[] = [];
  items.forEach((c, i) => {
    const row = rows.find((r) => r.c.source_id === c.source_id);
    if (row) row.nums.push(i + 1);
    else rows.push({ c, nums: [i + 1] });
  });
  return (
    <section className="px-5">
      <div className="flex items-baseline justify-between">
        <p className="meta text-mute">SOURCES · 来源</p>
        {asOf && <p className="meta text-mute">核对于 {formatDate(asOf.slice(0, 10))}</p>}
      </div>
      <ol ref={listRef} className="mt-2 border-t border-hair">
        {rows.map(({ c, nums }, i) => (
          // Collapsed rows stay in the DOM (hidden) so citation markers can still scroll to them after expanding.
          <li key={c.source_id} className={`border-b border-hair py-2.5 ${!all && i >= 8 ? "hidden" : ""}`}>
            {nums.map((n) => (
              <span key={n} id={`${scope}-${n}`} className="scroll-mt-16" />
            ))}
            <a href={c.url} target="_blank" rel="noreferrer" className="group grid grid-cols-[auto_minmax(0,1fr)_auto] items-start gap-x-2.5">
              <span className="meta w-[38px] pt-[2px] text-mute" title={nums.join(",")}>
                {nums.length > 2 ? `${nums.slice(0, 2).join(",")}+` : nums.join(",")}
              </span>
              <span className="min-w-0">
                <span className="block truncate text-[12.5px] font-medium group-hover:text-accent">{c.title}</span>
                <span className="mt-0.5 block truncate text-[11px] text-mute">
                  {c.platform}
                  {c.published_at && ` · ${formatDate(c.published_at.slice(0, 10))}`}
                </span>
              </span>
              <span className="flex items-center gap-1.5">
                <GradeBadge grade={c.grade} />
                <span className="text-mute group-hover:text-accent">↗</span>
              </span>
            </a>
          </li>
        ))}
      </ol>
      {rows.length > 8 && (
        <button onClick={() => setAll((x) => !x)} className="meta mt-2 text-ink underline underline-offset-4 hover:text-accent">
          {all ? "收起" : `展开全部 ${rows.length} 个来源`}
        </button>
      )}
    </section>
  );
}

export function citationIndex(items: Citation[]) {
  return Object.fromEntries(items.map((c, i) => [c.id, i + 1])) as Record<string, number>;
}
