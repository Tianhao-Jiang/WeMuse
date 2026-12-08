"use client";

import { forwardRef, useState } from "react";
import type { StyleCard } from "@/lib/types";
import { STYLE_BY_KEY, sortedMix } from "@/lib/taxonomy";

function cardNo(id: string) {
  let h = 0;
  for (let i = 0; i < id.length; i++) h = (h * 33 + id.charCodeAt(i)) >>> 0;
  return String(h % 10000).padStart(4, "0");
}

/** The shareable card; grows with its content so long names and formulas never clip in the PNG export. */
export const StyleCardView = forwardRef<
  HTMLDivElement,
  {
    card: StyleCard;
    editing?: boolean;
    onChange?: (c: StyleCard) => void;
  }
>(function StyleCardView({ card, editing = false, onChange }, ref) {
  const [draftKw, setDraftKw] = useState("");
  const mix = sortedMix(card.mix);
  const total = mix.reduce((s, [, v]) => s + v, 0) || 1;
  const date = new Date().toLocaleDateString("zh-CN", { year: "numeric", month: "2-digit", day: "2-digit" });

  return (
    <div ref={ref} className="relative min-h-[520px] rounded-[22px] bg-ink text-paper">
      {/* palette as a selvedge down the right edge */}
      <div className="absolute inset-y-0 right-0 flex w-5 flex-col overflow-hidden rounded-r-[22px]">
        {card.palette.slice(0, 5).map((c) => (
          <span key={c} className="flex-1" style={{ background: c }} />
        ))}
      </div>
      <div className="flex min-h-[520px] flex-col px-6 pb-5 pr-10 pt-6">
        <div className="flex items-center justify-between font-mono text-[9.5px] uppercase tracking-[0.18em] text-paper/55">
          <span>WeMuse · Style Card</span>
          <span>No.{cardNo(card.id)}</span>
        </div>

        {editing ? (
          <input
            value={card.name}
            onChange={(e) => onChange?.({ ...card, name: e.target.value.slice(0, 16) })}
            aria-label="名片名字"
            className="cn-title mt-7 w-full border-b border-paper/30 bg-transparent pb-1 text-[30px] leading-tight text-paper outline-none focus:border-paper"
          />
        ) : (
          <h2 className="cn-title mt-7 text-[30px] leading-[1.2]">{card.name}</h2>
        )}
        <p className="mt-3 text-[12.5px] leading-[1.7] text-paper/75">{card.summary}</p>

        <div className="mt-6 space-y-2">
          {mix.slice(0, 4).map(([k, v]) => (
            <div key={k} className="grid grid-cols-[64px_1fr_34px] items-center gap-2 text-[11.5px]">
              <span className="text-paper/80">{STYLE_BY_KEY[k]?.label ?? k}</span>
              <span className="h-[3px] overflow-hidden rounded-full bg-paper/15">
                <span className="block h-full rounded-full bg-paper" style={{ width: `${(v / total) * 100}%` }} />
              </span>
              <span className="text-right font-mono tnum text-paper/70">{Math.round((v / total) * 100)}</span>
            </div>
          ))}
        </div>

        <div className="mt-6 flex flex-wrap gap-1.5">
          {card.keywords.map((k) => (
            <span key={k} className="inline-flex items-center gap-1 rounded-full border border-paper/30 px-2.5 py-0.5 text-[11.5px]">
              {k}
              {editing && (
                <button aria-label={`删除 ${k}`} onClick={() => onChange?.({ ...card, keywords: card.keywords.filter((x) => x !== k) })} className="-mr-1 px-1 text-paper/60 hover:text-paper">
                  ×
                </button>
              )}
            </span>
          ))}
          {editing && card.keywords.length < 8 && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const v = draftKw.trim();
                if (v && !card.keywords.includes(v)) onChange?.({ ...card, keywords: [...card.keywords, v.slice(0, 8)] });
                setDraftKw("");
              }}
            >
              <input
                value={draftKw}
                onChange={(e) => setDraftKw(e.target.value)}
                placeholder="+ 关键词"
                aria-label="添加关键词"
                className="h-[22px] w-20 rounded-full border border-dashed border-paper/40 bg-transparent px-2.5 text-[11.5px] text-paper outline-none placeholder:text-paper/40"
              />
            </form>
          )}
        </div>

        <dl className="mt-auto grid grid-cols-[52px_1fr] gap-x-3 gap-y-2 border-t border-paper/15 pt-4 text-[11.5px] leading-relaxed">
          <dt className="font-mono text-[9.5px] uppercase tracking-[0.14em] text-paper/50">偏爱</dt>
          <dd className="text-paper/85">{card.loved_materials.join(" · ") || "—"}</dd>
          <dt className="font-mono text-[9.5px] uppercase tracking-[0.14em] text-paper/50">避开</dt>
          <dd className="text-paper/85">{card.avoid.join(" · ") || "—"}</dd>
          <dt className="font-mono text-[9.5px] uppercase tracking-[0.14em] text-paper/50">公式</dt>
          <dd className="font-mono text-[11px] text-paper">{card.signature_formula}</dd>
        </dl>
        <div className="mt-4 flex items-end justify-between">
          <span className="display text-[22px] italic text-paper/90">WeMuse</span>
          <span className="font-mono text-[9.5px] text-paper/45">{date}</span>
        </div>
      </div>
    </div>
  );
});
