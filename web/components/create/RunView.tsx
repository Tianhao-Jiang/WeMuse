"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useRef, useState } from "react";
import type { Look, Tier } from "@/lib/types";
import { CHECK, TIERS } from "@/lib/taxonomy";
import { LookCard } from "@/components/look/LookCard";
import { Icon } from "@/components/ui/Icon";

export type RunPhase = "parsing" | "formulas" | "looks" | "done" | "error";
const ORDER: Tier[] = ["safe", "personal", "breakthrough"];

function Typed({ text, delay = 0 }: { text: string; delay?: number }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    let i = 0;
    let t: ReturnType<typeof setTimeout>;
    const start = setTimeout(function tick() {
      i += 1;
      setN(i);
      if (i < text.length) t = setTimeout(tick, 18);
    }, delay);
    return () => {
      clearTimeout(start);
      clearTimeout(t);
    };
  }, [text, delay]);
  return (
    <span className={n < text.length ? "caret" : ""} aria-label={text}>
      {text.slice(0, n)}
    </span>
  );
}

function Step({ state, label, children }: { state: "wait" | "run" | "ok"; label: string; children?: React.ReactNode }) {
  return (
    <li className="relative pl-7">
      <span className="absolute left-0 top-[3px] grid h-[15px] w-[15px] place-items-center">
        {state === "ok" ? (
          <span className="grid h-[15px] w-[15px] place-items-center rounded-full bg-ink text-paper">
            <Icon name="check" size={10} strokeWidth={2.4} />
          </span>
        ) : state === "run" ? (
          <motion.span
            className="h-[15px] w-[15px] rounded-full border-[1.5px] border-ink border-t-transparent"
            animate={{ rotate: 360 }}
            transition={{ repeat: Infinity, duration: 0.9, ease: "linear" }}
          />
        ) : (
          <span className="h-[9px] w-[9px] rounded-full border border-ink/25" />
        )}
      </span>
      <p className={`text-[13.5px] ${state === "wait" ? "text-mute" : "text-ink"}`}>{label}</p>
      {children}
    </li>
  );
}

export function RunProgress({
  phase,
  sourceLabel,
  palette,
  formulas,
  lookCount,
  elapsed,
}: {
  phase: RunPhase;
  sourceLabel: string;
  palette: string[];
  formulas: { tier: string; formula: string }[];
  lookCount: number;
  elapsed: number | null;
}) {
  const parsedState = phase === "parsing" ? "run" : "ok";
  const formulaState = phase === "parsing" ? "wait" : phase === "formulas" ? "run" : "ok";
  const lookState = phase === "done" ? "ok" : phase === "looks" ? "run" : "wait";
  return (
    <ol className="space-y-4 rounded-[20px] border border-hair bg-card px-4 py-4">
      <Step state={parsedState} label={`读取「${sourceLabel}」`}>
        {palette.length > 0 && (
          <div className="mt-2 flex w-40 overflow-hidden rounded-md">
            {palette.slice(0, 5).map((c, i) => (
              <motion.span key={c + i} initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ delay: i * 0.05 }} className="h-3 flex-1 origin-left" style={{ background: c }} />
            ))}
          </div>
        )}
      </Step>
      <Step state={formulaState} label="先给出三条搭配公式">
        <ul className="mt-2 space-y-1.5">
          {formulas.map((f, i) => {
            const t = TIERS[f.tier as Tier] ?? TIERS.safe;
            return (
              <li key={i} className="grid grid-cols-[52px_1fr] gap-2 font-mono text-[11.5px] leading-relaxed">
                <span style={{ color: t.tone }}>
                  {t.index} {t.label}
                </span>
                <span className="text-ink-2">
                  <Typed text={f.formula} />
                </span>
              </li>
            );
          })}
        </ul>
      </Step>
      <Step state={lookState} label={lookState === "ok" ? `拼图与整套检查完成${elapsed ? ` · ${(elapsed / 1000).toFixed(1)}s` : ""}` : `拼图，并逐件检查材质与比例（${lookCount}/3）`} />
    </ol>
  );
}

export function ResultsCarousel({
  looks,
  animateIn,
  onApplySuggestion,
  applyingId,
}: {
  looks: Look[];
  animateIn: boolean;
  onApplySuggestion: (look: Look) => void;
  applyingId: string | null;
}) {
  const scroller = useRef<HTMLDivElement>(null);
  const [active, setActive] = useState(0);
  const sorted = [...looks].sort((a, b) => ORDER.indexOf(a.tier) - ORDER.indexOf(b.tier));

  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const onScroll = () => {
      const cards = Array.from(el.children) as HTMLElement[];
      const center = el.scrollLeft + el.clientWidth / 2;
      let best = 0;
      let bestD = Infinity;
      cards.forEach((c, i) => {
        const d = Math.abs(c.offsetLeft + c.clientWidth / 2 - center);
        if (d < bestD) {
          bestD = d;
          best = i;
        }
      });
      setActive(best);
    };
    el.addEventListener("scroll", onScroll, { passive: true });
    return () => el.removeEventListener("scroll", onScroll);
  }, []);

  const go = (i: number) => {
    const el = scroller.current;
    const card = el?.children[i] as HTMLElement | undefined;
    if (el && card) el.scrollTo({ left: card.offsetLeft - (el.clientWidth - card.clientWidth) / 2, behavior: "smooth" });
  };

  return (
    <div>
      <div className="sticky top-0 z-20 -mx-0 bg-paper/90 px-5 py-2.5 backdrop-blur-md">
        <div role="tablist" aria-label="三套方案" className="grid grid-cols-3 gap-1.5">
          {ORDER.map((tier, i) => {
            const look = sorted.find((l) => l.tier === tier);
            const t = TIERS[tier];
            const on = active === i;
            return (
              <button
                key={tier}
                role="tab"
                aria-selected={on}
                disabled={!look}
                onClick={() => go(i)}
                className={`relative flex h-10 items-center justify-center gap-1.5 rounded-full text-[13px] transition-colors ${
                  on ? "text-paper" : "text-ink"
                } disabled:text-mute`}
              >
                {on && <motion.span layoutId="tier-pill" className="absolute inset-0 rounded-full" style={{ background: t.tone }} transition={{ type: "spring", stiffness: 500, damping: 40 }} />}
                <span className="relative font-mono text-[10px] opacity-70">{t.index}</span>
                <span className="relative font-medium">{t.label}</span>
                {look && (
                  <span
                    className="relative h-1.5 w-1.5 rounded-full"
                    title={CHECK[look.check.status].label}
                    style={{ background: on ? "var(--paper)" : CHECK[look.check.status].tone }}
                  />
                )}
              </button>
            );
          })}
        </div>
      </div>
      <div ref={scroller} className="no-scrollbar snap-x-mandatory flex gap-3 overflow-x-auto scroll-smooth px-5 pb-2 pt-2">
        {ORDER.map((tier) => {
          const look = sorted.find((l) => l.tier === tier);
          return (
            <div key={tier} className="w-[88%] shrink-0 snap-center">
              <AnimatePresence mode="wait">
                {look ? (
                  <motion.div key={look.tier} initial={animateIn ? { opacity: 0, y: 16 } : false} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}>
                    <LookCard look={look} animateIn={animateIn} onApplySuggestion={onApplySuggestion} applying={applyingId === look.id} />
                  </motion.div>
                ) : (
                  <motion.div key="skel" exit={{ opacity: 0 }} className="overflow-hidden rounded-[22px] border border-hair bg-card p-4">
                    <div className="skeleton h-3 w-24 rounded" />
                    <div className="skeleton mt-4 aspect-[4/5] w-full rounded-2xl" />
                    <div className="skeleton mt-4 h-5 w-40 rounded" />
                    <div className="skeleton mt-3 h-3 w-full rounded" />
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          );
        })}
      </div>
      <p className="mt-2 text-center text-[11.5px] text-mute">左右滑动查看三套 · 点「换上」直接采纳替换建议</p>
    </div>
  );
}
