"use client";

import Link from "next/link";
import { useState } from "react";
import type { DupeOption } from "@/lib/kb-types";
import { AVAILABILITY_LABEL, formatCnyBand, formatDate, formatPrice } from "@/lib/kb-labels";
import { slugOf } from "@/lib/kb-api";
import { Cite, CopyChip } from "../Bits";

const LEVELS: { key: DupeOption["level"]; label: string; en: string }[] = [
  { key: "exact", label: "同款", en: "EXACT" },
  { key: "similar", label: "近似牌", en: "SIMILAR" },
  { key: "budget", label: "预算平替", en: "BUDGET" },
];

const PLATFORM: Record<string, string> = { taobao: "淘宝", jd: "京东" };

export function DupeTabs({ options, index, scope, title }: { options: DupeOption[]; index: Record<string, number>; scope: string; title?: string }) {
  const present = LEVELS.filter((l) => options.some((o) => o.level === l.key));
  const [level, setLevel] = useState<DupeOption["level"]>(present.find((l) => l.key === "budget")?.key ?? present[0]?.key ?? "budget");
  if (!options.length) return null;
  const list = options.filter((o) => o.level === level);
  return (
    <div>
      {title && <p className="px-5 text-[13px] font-semibold">{title}</p>}
      <div className="mx-5 mt-2 grid grid-cols-3 border border-ink" role="tablist">
        {LEVELS.map((l) => {
          const has = options.some((o) => o.level === l.key);
          const on = level === l.key;
          return (
            <button
              key={l.key}
              role="tab"
              aria-selected={on}
              disabled={!has}
              onClick={() => setLevel(l.key)}
              className={`flex h-10 flex-col items-center justify-center border-r border-ink last:border-r-0 disabled:opacity-35 ${on ? "bg-ink text-white" : "bg-card text-ink"}`}
            >
              <span className="text-[12.5px] font-semibold leading-none">{l.label}</span>
              <span className="meta mt-0.5 text-[8.5px] opacity-70">{l.en}</span>
            </button>
          );
        })}
      </div>
      <ul className="mt-3 space-y-3 px-5">
        {list.map((o, i) => (
          <li key={`${o.label}-${i}`} className="rounded-[2px] border border-hair bg-card p-3.5">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                {o.brand ? (
                  <Link href={`/brands/${encodeURIComponent(slugOf(o.brand.id))}`} className="brandmark text-[16px] hover:text-accent">
                    {o.brand.label}
                  </Link>
                ) : (
                  <p className="text-[14px] font-semibold">{o.label}</p>
                )}
                {o.brand && o.label !== o.brand.label && <p className="mt-0.5 text-[12.5px] text-graphite">{o.label}</p>}
              </div>
              <div className="shrink-0 text-right">
                {o.price ? (
                  <p className="font-mono text-[13px] tnum">{formatPrice(o.price)}</p>
                ) : o.estimated_price_cny ? (
                  <p className="font-mono text-[13px] tnum">{formatCnyBand(o.estimated_price_cny)}</p>
                ) : null}
                {o.estimated_price_cny && !o.price && <p className="meta text-[9px] text-mute">编辑价格带</p>}
                {o.availability && o.availability !== "unknown" && (
                  <p className="meta text-[9px] text-accent">
                    {AVAILABILITY_LABEL[o.availability as keyof typeof AVAILABILITY_LABEL] ?? o.availability}
                    {o.availability_observed_on && ` · ${formatDate(o.availability_observed_on)}`}
                  </p>
                )}
              </div>
            </div>
            {o.reason && (
              <p className="mt-2 text-[12.5px] leading-relaxed text-graphite">
                {o.reason}
                <Cite ids={o.citation_ids} index={index} scope={scope} />
              </p>
            )}
            {o.keywords.length > 0 && (
              <div className="mt-2.5 space-y-1.5">
                {o.keywords.map((k) => (
                  <CopyChip key={`${k.platform}-${k.query}`} text={k.query} label={PLATFORM[k.platform] ?? k.platform} />
                ))}
              </div>
            )}
            {o.url && (
              <a href={o.url} target="_blank" rel="noreferrer" className="meta mt-2 inline-block text-accent">
                查看 ↗
              </a>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
