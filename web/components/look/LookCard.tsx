"use client";

import { AnimatePresence, motion } from "framer-motion";
import Link from "next/link";
import { useState } from "react";
import type { Item, Look } from "@/lib/types";
import { ATTRIBUTE_LABEL, RELATION_LABEL, SCENE_LABEL, SLOT_LABEL, STYLE_BY_KEY, formatAttrValue, sortedMix } from "@/lib/taxonomy";
import { CheckBadge, EvidenceTag, TierMark } from "@/components/ui/Badges";
import { Icon } from "@/components/ui/Icon";
import { GarmentThumb, LookCollage } from "./LookCollage";
import { SaveBar } from "./SaveBar";

export function itemById(look: Look, id: string): Item | undefined {
  return look.items.find((li) => li.item.id === id)?.item ?? (look.swap_suggestion?.to.id === id ? look.swap_suggestion.to : undefined);
}

export function MixLine({ mix, className = "" }: { mix: Look["target_style"]["mix"]; className?: string }) {
  const parts = sortedMix(mix);
  const total = parts.reduce((s, [, v]) => s + v, 0) || 1;
  return (
    <div className={className}>
      <div className="flex h-1.5 overflow-hidden rounded-full bg-paper-2">
        {parts.map(([k, v]) => (
          <span key={k} style={{ width: `${(v / total) * 100}%`, background: STYLE_BY_KEY[k]?.chart ?? "#999" }} />
        ))}
      </div>
      <div className="mt-1.5 flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-graphite">
        {parts.slice(0, 3).map(([k, v]) => (
          <span key={k} className="tnum inline-flex items-center gap-1">
            <span className="h-1.5 w-1.5 rounded-full" style={{ background: STYLE_BY_KEY[k]?.chart }} />
            {STYLE_BY_KEY[k]?.label ?? k} {Math.round((v / total) * 100)}%
          </span>
        ))}
      </div>
    </div>
  );
}

export function LookCard({
  look,
  animateIn = false,
  onApplySuggestion,
  applying = false,
}: {
  look: Look;
  animateIn?: boolean;
  onApplySuggestion?: (look: Look) => void;
  applying?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const core = itemById(look, look.core_item_id);
  const sug = look.swap_suggestion;
  const sugFrom = sug ? itemById(look, sug.from_id) : undefined;

  return (
    <article className="overflow-hidden rounded-[22px] border border-hair bg-card">
      <div className="flex items-center justify-between px-4 pb-1 pt-4">
        <TierMark tier={look.tier} />
        <CheckBadge status={look.check.status} compact />
      </div>

      <LookCollage look={look} animateIn={animateIn} numbered className="mx-auto w-[92%]" />

      <div className="px-4 pb-4">
        <h3 className="cn-title text-[21px] leading-snug">{look.title}</h3>
        <p className="mt-1.5 text-[12.5px] text-graphite">
          目标风格 <span className="text-ink">{look.target_style.label}</span>
          <span className="mx-1.5 text-mute">·</span>
          公约 {STYLE_BY_KEY[look.charter.series]?.label ?? look.charter.series} {look.charter.version}
        </p>
        <MixLine mix={look.target_style.mix} className="mt-3" />

        <p className="mt-5 rounded-xl bg-paper-2/60 px-3.5 py-3 font-mono text-[12px] leading-relaxed text-ink-2">
          {look.formula}
        </p>

        {core && (
          <div className="mt-5 flex items-center gap-3 border-t border-hair pt-4">
            <GarmentThumb item={core} size={48} />
            <div className="min-w-0">
              <p className="eyebrow">核心单品</p>
              <p className="truncate text-[14px] font-medium">{core.name}</p>
            </div>
          </div>
        )}

        <ul className="mt-4 divide-y divide-hair border-y border-hair">
          {look.material_relations.slice(0, 2).map((r, i) => {
            const a = itemById(look, r.a);
            const b = itemById(look, r.b);
            return (
              <li key={i} className="flex gap-3 py-3">
                {a && b && (
                  <span className="flex shrink-0 items-center" aria-label={`${a.name} 与 ${b.name}`}>
                    <GarmentThumb item={a} size={34} />
                    <span className="-mx-1 z-10 grid h-4 w-4 place-items-center rounded-full bg-card font-mono text-[9px] text-graphite ring-1 ring-hair">×</span>
                    <GarmentThumb item={b} size={34} />
                  </span>
                )}
                <span className="min-w-0">
                  <span className="eyebrow flex items-center gap-2">
                    <span className="tnum">M{i + 1}</span>
                    <span>{RELATION_LABEL[r.kind] ?? r.kind}</span>
                  </span>
                  <span className="mt-0.5 block text-[13px] leading-relaxed text-ink-2">{r.text}</span>
                </span>
              </li>
            );
          })}
        </ul>

        {sug && (
          <div className="mt-4 flex items-start gap-3 rounded-2xl border border-dashed border-hair-2 p-3">
            <GarmentThumb item={sug.to} size={44} />
            <div className="min-w-0 flex-1">
              <p className="eyebrow">替换建议 · {SLOT_LABEL[sug.slot]}</p>
              <p className="mt-0.5 text-[13px] leading-relaxed">
                {sugFrom ? `${sugFrom.name} → ` : ""}
                <span className="font-medium">{sug.to.name}</span>
              </p>
              <p className="mt-0.5 text-[12px] leading-relaxed text-graphite">{sug.reason}</p>
            </div>
            {onApplySuggestion && (
              <button
                type="button"
                onClick={() => onApplySuggestion(look)}
                disabled={applying}
                className="shrink-0 self-center rounded-full border border-ink px-3 py-1.5 text-[12px] font-medium transition-colors hover:bg-ink hover:text-paper disabled:opacity-40"
              >
                {applying ? "换上中" : "换上"}
              </button>
            )}
          </div>
        )}

        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          className="mt-4 flex w-full items-center justify-between py-1 text-[13px]"
        >
          <span className="font-medium">轮廓 · 层次 · 场景 · 材质证据</span>
          <motion.span animate={{ rotate: open ? 180 : 0 }} className="text-graphite">
            <Icon name="chevron-down" size={18} />
          </motion.span>
        </button>
        <AnimatePresence initial={false}>
          {open && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }}
              className="overflow-hidden"
            >
              <LookDetails look={look} />
            </motion.div>
          )}
        </AnimatePresence>

        <div className="mt-4">
          <SaveBar lookId={look.id} compact />
        </div>
        <Link
          href={`/looks/${look.id}`}
          className="mt-2 flex h-11 w-full items-center justify-center gap-1.5 rounded-full bg-ink text-[14px] font-medium text-paper transition-transform active:scale-[0.98]"
        >
          锁定 · 替换 · 用一句话改
          <Icon name="arrow-right" size={16} />
        </Link>
      </div>
    </article>
  );
}

export function LookDetails({ look }: { look: Look }) {
  return (
    <div className="space-y-4 pb-1 pt-3 text-[13px] leading-relaxed">
      <dl className="grid grid-cols-[52px_1fr] gap-x-3 gap-y-3">
        <dt className="eyebrow pt-0.5">轮廓</dt>
        <dd>{look.details.silhouette}</dd>
        <dt className="eyebrow pt-0.5">层次</dt>
        <dd>{look.details.layering}</dd>
        <dt className="eyebrow pt-0.5">场景</dt>
        <dd className="flex flex-wrap gap-1.5">
          {look.details.occasions.map((o) => (
            <span key={o} className="rounded-full bg-paper-2 px-2.5 py-0.5 text-[12px]">
              {SCENE_LABEL[o] ?? o}
            </span>
          ))}
        </dd>
      </dl>
      <div>
        <p className="eyebrow mb-2">材质证据</p>
        <ul className="divide-y divide-hair rounded-xl border border-hair">
          {look.details.material_evidence.slice(0, 8).map((e, i) => {
            const it = itemById(look, e.item_id);
            return (
              <li key={i} className="flex items-center gap-2 px-3 py-2 text-[12.5px]">
                <span className="w-[38%] truncate text-graphite">{it?.name ?? e.item_id}</span>
                <span className="w-9 shrink-0 text-mute">{ATTRIBUTE_LABEL[e.attribute] ?? e.attribute}</span>
                <span className="min-w-0 flex-1 truncate">{e.value ? formatAttrValue(e.attribute, e.value) : "—"}</span>
                <EvidenceTag evidence={e.evidence} />
              </li>
            );
          })}
        </ul>
      </div>
      {look.check.notes.length > 0 && (
        <div>
          <p className="eyebrow mb-2">整套检查</p>
          <ul className="space-y-2">
            {look.check.notes.map((n, i) => (
              <li key={i} className="flex gap-2">
                <span className="mt-0.5">
                  <CheckBadge status={n.status} compact />
                </span>
                <span className="text-ink-2">{n.text}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
