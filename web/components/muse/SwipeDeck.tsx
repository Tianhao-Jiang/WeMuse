"use client";

import { AnimatePresence, animate, motion, useMotionValue, useTransform, type MotionValue } from "framer-motion";
import { useEffect, useState } from "react";
import type { MuseCard, Vote } from "@/lib/types";
import { STYLE_BY_KEY, sortedMix } from "@/lib/taxonomy";
import { LookCollage } from "@/components/look/LookCollage";
import { Icon } from "@/components/ui/Icon";

const THRESHOLD = 110;

function Stamp({ label, opacity, className }: { label: string; opacity: MotionValue<number>; className: string }) {
  return (
    <motion.span
      style={{ opacity }}
      className={`pointer-events-none absolute z-10 rounded-md border-2 px-2.5 py-1 font-sans text-[18px] font-semibold tracking-wider ${className}`}
    >
      {label}
    </motion.span>
  );
}

function TopCard({ card, onVote, exitTo }: { card: MuseCard; onVote: (v: Vote) => void; exitTo: Vote | null }) {
  const x = useMotionValue(0);
  const y = useMotionValue(0);
  const rotate = useTransform(x, [-220, 220], [-14, 14]);
  const like = useTransform(x, [30, THRESHOLD], [0, 1]);
  const nope = useTransform(x, [-THRESHOLD, -30], [1, 0]);
  const tryO = useTransform(y, [-THRESHOLD, -30], [1, 0]);

  useEffect(() => {
    if (!exitTo) return;
    const to = exitTo === "like" ? { x: 520, y: 40 } : exitTo === "dislike" ? { x: -520, y: 40 } : { x: 0, y: -720 };
    animate(x, to.x, { duration: 0.35, ease: [0.22, 1, 0.36, 1] });
    animate(y, to.y, { duration: 0.35, ease: [0.22, 1, 0.36, 1] });
  }, [exitTo, x, y]);

  const mix = sortedMix(card.style_mix).slice(0, 2);
  return (
    <motion.div
      className="absolute inset-0 cursor-grab touch-none active:cursor-grabbing"
      style={{ x, y, rotate }}
      drag
      dragSnapToOrigin
      dragElastic={0.9}
      onDragEnd={(_, info) => {
        if (info.offset.x > THRESHOLD || info.velocity.x > 700) onVote("like");
        else if (info.offset.x < -THRESHOLD || info.velocity.x < -700) onVote("dislike");
        else if (info.offset.y < -THRESHOLD || info.velocity.y < -700) onVote("try");
      }}
      initial={{ scale: 0.96, opacity: 0.6 }}
      animate={{ scale: 1, opacity: 1 }}
    >
      <article className="relative flex h-full flex-col overflow-hidden rounded-[26px] border border-hair bg-card shadow-[0_24px_50px_-30px_rgba(20,20,20,0.45)]">
        <Stamp label="喜欢" opacity={like} className="left-5 top-6 -rotate-12 border-ink text-ink" />
        <Stamp label="不喜欢" opacity={nope} className="right-5 top-6 rotate-12 border-graphite text-graphite" />
        <Stamp label="想试试" opacity={tryO} className="bottom-28 left-1/2 -translate-x-1/2 border-lacquer text-lacquer" />
        <div className="min-h-0 flex-1 px-4 pt-4">
          <LookCollage look={card.look} showPalette={false} className="mx-auto h-full w-auto max-w-full" />
        </div>
        <div className="border-t border-hair px-5 pb-5 pt-4">
          <div className="flex items-center gap-2">
            {mix.map(([k]) => (
              <span key={k} className="inline-flex items-center gap-1.5 text-[11.5px] text-graphite">
                <span className="h-2 w-2 rounded-full" style={{ background: STYLE_BY_KEY[k]?.chart }} />
                {STYLE_BY_KEY[k]?.label}
              </span>
            ))}
          </div>
          <h3 className="cn-title mt-1.5 text-[22px] leading-snug">{card.title}</h3>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {card.tags.slice(0, 4).map((t) => (
              <span key={t} className="rounded-full bg-paper-2 px-2.5 py-0.5 text-[11.5px] text-ink-2">
                {t}
              </span>
            ))}
          </div>
        </div>
      </article>
    </motion.div>
  );
}

export function SwipeDeck({ cards, onComplete }: { cards: MuseCard[]; onComplete: (votes: { card_id: string; vote: Vote }[]) => void }) {
  const [index, setIndex] = useState(0);
  const [votes, setVotes] = useState<{ card_id: string; vote: Vote }[]>([]);
  const [exiting, setExiting] = useState<Vote | null>(null);

  const vote = (v: Vote) => {
    if (exiting || index >= cards.length) return;
    setExiting(v);
    const nextVotes = [...votes, { card_id: cards[index].id, vote: v }];
    setTimeout(() => {
      setVotes(nextVotes);
      setExiting(null);
      if (index + 1 >= cards.length) onComplete(nextVotes);
      setIndex((i) => i + 1);
    }, 260);
  };

  const undo = () => {
    if (!votes.length || exiting) return;
    setVotes((v) => v.slice(0, -1));
    setIndex((i) => i - 1);
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "ArrowRight") vote("like");
      else if (e.key === "ArrowLeft") vote("dislike");
      else if (e.key === "ArrowUp") vote("try");
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  const card = cards[index];
  const behind = cards.slice(index + 1, index + 3);

  return (
    <div>
      <div className="flex items-center gap-3 px-5">
        <span className="font-mono text-[12px] tnum">
          {String(Math.min(index + 1, cards.length)).padStart(2, "0")}
          <span className="text-mute"> / {String(cards.length).padStart(2, "0")}</span>
        </span>
        <div className="h-[2px] flex-1 overflow-hidden rounded-full bg-ink/10">
          <motion.div className="h-full bg-ink" animate={{ width: `${(index / cards.length) * 100}%` }} transition={{ ease: [0.22, 1, 0.36, 1] }} />
        </div>
        <button onClick={undo} disabled={!votes.length} className="hit relative text-[12.5px] text-graphite disabled:opacity-30">
          上一张
        </button>
      </div>

      <div className="relative mx-5 mt-4 h-[min(64dvh,540px)]">
        {behind
          .slice()
          .reverse()
          .map((c, i, arr) => {
            const depth = arr.length - i;
            return (
              <div
                key={c.id}
                aria-hidden
                className="absolute inset-0 rounded-[26px] border border-hair bg-card transition-transform duration-300"
                style={{ transform: `translateY(${depth * 10}px) scale(${1 - depth * 0.04})`, opacity: 1 - depth * 0.25 }}
              />
            );
          })}
        <AnimatePresence>{card && <TopCard key={card.id} card={card} onVote={vote} exitTo={exiting} />}</AnimatePresence>
      </div>

      <div className="mt-6 flex items-center justify-center gap-5">
        <button onClick={() => vote("dislike")} aria-label="不喜欢" className="grid h-14 w-14 place-items-center rounded-full border border-hair-2 bg-card text-graphite transition-transform active:scale-90">
          <Icon name="x-mark" size={22} />
        </button>
        <button onClick={() => vote("try")} aria-label="想尝试" className="flex h-12 items-center gap-1.5 rounded-full border border-lacquer/50 px-4 text-[13px] font-medium text-lacquer transition-transform active:scale-95">
          <Icon name="arrow-up" size={16} />
          想试试
        </button>
        <button onClick={() => vote("like")} aria-label="喜欢" className="grid h-14 w-14 place-items-center rounded-full bg-ink text-paper transition-transform active:scale-90">
          <Icon name="heart" size={22} />
        </button>
      </div>
      <p className="mt-3 text-center text-[11.5px] text-mute">左滑不喜欢 · 右滑喜欢 · 上滑想尝试（键盘方向键也行）</p>
    </div>
  );
}
