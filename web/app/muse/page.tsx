"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { MuseCard, StyleCard, StyleKey, Vote } from "@/lib/types";
import { normalizeMix } from "@/lib/taxonomy";
import { SwipeDeck } from "@/components/muse/SwipeDeck";
import { StyleCardView } from "@/components/muse/StyleCardView";
import { MixSheet } from "@/components/style/MixSheet";
import { Button, ErrorState, PageHeader } from "@/components/ui/Primitives";
import { toast } from "@/components/ui/Toast";

type Phase = "intro" | "deck" | "making" | "card";

export default function MusePage() {
  const router = useRouter();
  const { styleCard, setStyleCard, styleMix, setMix, setStyles } = useStore();
  const [phase, setPhase] = useState<Phase>(styleCard ? "card" : "intro");
  const [deck, setDeck] = useState<MuseCard[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [card, setCard] = useState<StyleCard | null>(styleCard);
  const [editing, setEditing] = useState(false);
  const [mixOpen, setMixOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const cardRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (phase === "deck" && !deck) {
      api.museDeck().then(setDeck).catch((e) => setError((e as Error).message));
    }
  }, [phase, deck]);

  useEffect(() => {
    if (!styleCard) api.getStyleCard().then((c) => c && (setCard(c), setStyleCard(c), setPhase("card"))).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function complete(votes: { card_id: string; vote: Vote }[]) {
    setPhase("making");
    try {
      const [c] = await Promise.all([api.museCard(votes, styleMix), new Promise((r) => setTimeout(r, 900))]);
      setCard(c);
      setStyleCard(c);
      setPhase("card");
    } catch (e) {
      setError((e as Error).message);
      setPhase("deck");
    }
  }

  async function save(next: StyleCard) {
    setSaving(true);
    try {
      const saved = await api.putStyleCard(next);
      setCard(saved ?? next);
      setStyleCard(saved ?? next);
      const keys = Object.keys(next.mix) as StyleKey[];
      setStyles(keys);
      setMix(normalizeMix(next.mix));
      setEditing(false);
      toast("名片已保存，推荐会按它来");
    } catch (e) {
      toast((e as Error).message, "lacquer");
    } finally {
      setSaving(false);
    }
  }

  async function download() {
    if (!cardRef.current || !card) return;
    try {
      const { toPng } = await import("html-to-image");
      const url = await toPng(cardRef.current, { pixelRatio: 3, cacheBust: true });
      const a = document.createElement("a");
      a.href = url;
      a.download = `WeMuse-${card.name}.png`;
      a.click();
    } catch {
      toast("导出失败，可以直接截图分享", "lacquer");
    }
  }

  return (
    <div className="pb-8">
      <PageHeader overline="No.02 — 风格名片" title="风格名片" en="Muse Card">
        {phase === "intro" && (
          <p className="mt-3 text-[14px] leading-relaxed text-graphite">
            滑 10 张授权穿搭，喜欢、不喜欢、想试试。不问问题，只看反应。
          </p>
        )}
      </PageHeader>

      <AnimatePresence mode="wait">
        {phase === "intro" && (
          <motion.section key="intro" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="px-5">
            <ol className="divide-y divide-hair border-y border-hair">
              {[
                ["右滑", "喜欢", "会提高这类风格的占比"],
                ["左滑", "不喜欢", "会记成要避开的元素"],
                ["上滑", "想试试", "放进探索，偶尔推给你"],
              ].map(([g, t, d], i) => (
                <li key={g} className="grid grid-cols-[28px_56px_1fr] items-baseline gap-2 py-4">
                  <span className="font-mono text-[11px] text-mute">0{i + 1}</span>
                  <span className="text-[15px] font-medium">{g}</span>
                  <span className="text-[13px] text-graphite">
                    <span className="text-ink">{t}</span> — {d}
                  </span>
                </li>
              ))}
            </ol>
            <p className="mt-5 text-[12.5px] leading-relaxed text-mute">
              示例图均为授权或自绘平铺图。你的选择只存在这台设备和本次会话里。
            </p>
            <Button size="lg" className="mt-6 w-full" iconRight="arrow-right" onClick={() => setPhase("deck")}>
              开始，约 40 秒
            </Button>
          </motion.section>
        )}

        {phase === "deck" && (
          <motion.section key="deck" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            {error ? (
              <ErrorState message={error} onRetry={() => { setError(null); setDeck(null); }} />
            ) : deck ? (
              <SwipeDeck cards={deck} onComplete={complete} />
            ) : (
              <div className="mx-5 skeleton h-[60dvh] rounded-[26px]" />
            )}
          </motion.section>
        )}

        {phase === "making" && (
          <motion.section key="making" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="grid h-[60dvh] place-items-center px-5 text-center">
            <div>
              <motion.div className="mx-auto h-16 w-12 rounded-md bg-ink" animate={{ rotateY: [0, 180, 360] }} transition={{ duration: 1.4, repeat: Infinity, ease: "easeInOut" }} />
              <p className="cn-title mt-6 text-[18px]">正在排版你的名片</p>
              <p className="mt-2 text-[13px] text-graphite">把喜欢的材质、颜色和比例归纳成一句话</p>
            </div>
          </motion.section>
        )}

        {phase === "card" && card && (
          <motion.section
            key="card"
            initial={{ opacity: 0, rotateX: 12, y: 24 }}
            animate={{ opacity: 1, rotateX: 0, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            className="px-5"
            style={{ perspective: 900 }}
          >
            <StyleCardView ref={cardRef} card={card} editing={editing} onChange={setCard} />
            {editing ? (
              <div className="mt-4 grid grid-cols-2 gap-2">
                <Button variant="line" onClick={() => setMixOpen(true)}>
                  调风格占比
                </Button>
                <Button onClick={() => save(card)} disabled={saving}>
                  {saving ? "保存中" : "保存修改"}
                </Button>
                <Button variant="ghost" className="col-span-2" onClick={() => { setCard(styleCard); setEditing(false); }}>
                  放弃修改
                </Button>
              </div>
            ) : (
              <>
                <Button size="lg" className="mt-4 w-full" icon="sparkle" onClick={() => router.push("/create?source=muse")}>
                  按这张名片生成三套
                </Button>
                <div className="mt-2 grid grid-cols-3 gap-2">
                  <Button variant="line" size="sm" icon="edit" onClick={() => setEditing(true)}>
                    编辑
                  </Button>
                  <Button variant="line" size="sm" icon="download" onClick={download}>
                    存图
                  </Button>
                  <Button variant="line" size="sm" icon="refresh" onClick={() => { setDeck(null); setPhase("deck"); }}>
                    重测
                  </Button>
                </div>
              </>
            )}
          </motion.section>
        )}
      </AnimatePresence>

      {card && (
        <MixSheet
          open={mixOpen}
          onClose={() => setMixOpen(false)}
          keys={Object.keys(card.mix).filter((k) => (card.mix[k as StyleKey] ?? 0) > 0.001) as StyleKey[]}
          mix={card.mix}
          onSave={(keys, mix) => {
            setCard({ ...card, mix: Object.fromEntries(keys.map((k) => [k, mix[k] ?? 0])) });
            setMixOpen(false);
          }}
        />
      )}
    </div>
  );
}
