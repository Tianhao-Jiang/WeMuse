"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { Look, ModifyResponse, Slot } from "@/lib/types";
import { ATTRIBUTE_LABEL, CHECK, SLOT_LABEL, STYLE_BY_KEY, formatAttrValue } from "@/lib/taxonomy";
import { LookCollage, GarmentThumb } from "@/components/look/LookCollage";
import { LookDetails, MixLine } from "@/components/look/LookCard";
import { SaveBar } from "@/components/look/SaveBar";
import { SwapSheet } from "@/components/look/SwapSheet";
import { Interpretation, ModifyBar } from "@/components/look/ModifyBar";
import { CheckBadge, EvidenceLegend, EvidenceMark, TierMark } from "@/components/ui/Badges";
import { Icon } from "@/components/ui/Icon";
import { ErrorState } from "@/components/ui/Primitives";
import { toast } from "@/components/ui/Toast";

export default function LookPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const replaceLookInRun = useStore((s) => s.replaceLookInRun);
  const [look, setLook] = useState<Look | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<Look[]>([]);
  const [selected, setSelected] = useState<Slot | null>(null);
  const [swapSlot, setSwapSlot] = useState<Slot | null>(null);
  const [changed, setChanged] = useState<Slot[]>([]);
  const [interp, setInterp] = useState<ModifyResponse["interpretation"] | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    setError(null);
    api.look(id).then(setLook).catch((e) => setError((e as Error).message));
  }, [id]);
  useEffect(load, [load]);

  if (error) return <div className="pt-16"><ErrorState message={error} onRetry={load} /></div>;
  if (!look) {
    return (
      <div className="px-5 pt-6" aria-busy>
        <div className="skeleton h-3 w-32 rounded" />
        <div className="skeleton mt-6 aspect-[4/5] w-full rounded-[22px]" />
      </div>
    );
  }

  function adopt(next: Look, changedSlots: Slot[]) {
    if (look) {
      setHistory((h) => [...h, look]);
      replaceLookInRun(look.id, next);
    }
    setLook(next);
    setChanged(changedSlots);
    setTimeout(() => setChanged([]), 3200);
    window.history.replaceState(null, "", `/looks/${next.id}`);
  }

  async function toggleLock(itemId: string, locked: boolean) {
    if (!look) return;
    try {
      const next = await api.lock(look.id, itemId, locked);
      setLook(next);
      replaceLookInRun(look.id, next);
    } catch (e) {
      toast((e as Error).message, "lacquer");
    }
  }

  async function pick(slot: Slot, itemId: string) {
    if (!look) return;
    try {
      const next = await api.swap(look.id, slot, itemId);
      adopt(next, [slot]);
      setSwapSlot(null);
      setInterp(null);
      toast(`已替换${SLOT_LABEL[slot]} · 整套${CHECK[next.check.status].short}`, next.check.status === "hard_conflict" ? "lacquer" : "ink");
    } catch (e) {
      toast((e as Error).message, "lacquer");
    }
  }

  async function modify(text: string) {
    if (!look) return false;
    setBusy(true);
    try {
      const res = await api.modify(look.id, text);
      setInterp(res.interpretation);
      adopt(res.look, res.diff.map((d) => d.slot));
      toast(res.diff.length ? `改了 ${res.diff.length} 处 · 整套${CHECK[res.look.check.status].short}` : "按你的意思检查过了，不需要换");
      return true;
    } catch (e) {
      toast((e as Error).message, "lacquer");
      return false;
    } finally {
      setBusy(false);
    }
  }

  function undo() {
    const prev = history[history.length - 1];
    if (!prev) return;
    setHistory((h) => h.slice(0, -1));
    setLook(prev);
    setInterp(null);
    replaceLookInRun(look!.id, prev);
    window.history.replaceState(null, "", `/looks/${prev.id}`);
  }

  const versions = [...history, look];

  return (
    <div className="pb-40">
      <header className="flex items-center justify-between px-3 pt-[max(12px,env(safe-area-inset-top))]">
        <button onClick={() => router.back()} aria-label="返回" className="grid h-11 w-11 place-items-center rounded-full hover:bg-ink/5">
          <Icon name="arrow-left" size={20} />
        </button>
        <div className="flex items-center gap-1 font-mono text-[11px] text-graphite" aria-label="版本">
          {versions.slice(-4).map((v, i, arr) => (
            <span key={v.id} className="flex items-center gap-1">
              <span className={i === arr.length - 1 ? "rounded-full bg-ink px-2 py-0.5 text-paper" : ""}>v{v.version}</span>
              {i < arr.length - 1 && <span className="text-mute">→</span>}
            </span>
          ))}
        </div>
        <button
          onClick={undo}
          disabled={!history.length}
          className="h-11 rounded-full px-3 text-[13px] text-graphite hover:bg-ink/5 disabled:opacity-30"
        >
          撤销
        </button>
      </header>

      <section className="px-5">
        <div className="flex items-center justify-between">
          <TierMark tier={look.tier} />
          <CheckBadge status={look.check.status} />
        </div>
        <h1 className="cn-title mt-3 text-[26px] leading-snug">{look.title}</h1>
        <p className="mt-1 font-mono text-[11.5px] text-graphite">{look.formula}</p>
      </section>

      <div className="relative mx-5 mt-4 rounded-[24px] border border-hair bg-card">
        <LookCollage
          look={look}
          numbered
          selectedSlot={selected}
          changedSlots={changed}
          onSelect={(s) => setSelected((p) => (p === s ? null : s))}
          className="mx-auto w-[94%]"
        />
      </div>
      <p className="mx-5 mt-2 text-right text-[11.5px] text-mute">点图里的单品可以选中它</p>

      <AnimatePresence>
        {interp && (
          <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} className="mx-5 mt-3">
            <Interpretation data={interp} />
          </motion.div>
        )}
      </AnimatePresence>

      <section className="mt-6 px-5">
        <h2 className="flex items-baseline justify-between">
          <span className="cn-title text-[17px]">单品</span>
          <span className="text-[12px] text-graphite">锁住想留的，其余随便换</span>
        </h2>
        <EvidenceLegend className="mt-2" />
        <ul className="mt-3 divide-y divide-hair border-y border-hair">
          {look.items.map((li, idx) => {
            const isSel = selected === li.slot;
            const isChanged = changed.includes(li.slot);
            const comp = li.item.materials.composition;
            return (
              <motion.li
                key={li.item.id}
                layout
                animate={{ backgroundColor: isChanged ? "rgba(163,38,27,0.07)" : isSel ? "rgba(20,20,20,0.04)" : "rgba(0,0,0,0)" }}
                transition={{ duration: 0.4 }}
                className="-mx-2 flex items-center gap-3 rounded-xl px-2 py-3"
                onClick={() => setSelected(li.slot)}
              >
                <span className="w-5 font-mono text-[10.5px] text-mute tnum">{String(idx + 1).padStart(2, "0")}</span>
                <GarmentThumb item={li.item} size={50} />
                <div className="min-w-0 flex-1">
                  <p className="flex items-center gap-1.5 text-[11px] text-graphite">
                    {SLOT_LABEL[li.slot]}
                    {li.item.id === look.core_item_id && <span className="rounded-sm bg-ink px-1 text-[9.5px] text-paper">核心</span>}
                    {isChanged && <span className="rounded-sm bg-lacquer px-1 text-[9.5px] text-paper">新</span>}
                  </p>
                  <p className="truncate text-[14px] font-medium">{li.item.name}</p>
                  <p className="mt-0.5 flex min-w-0 items-center gap-1 text-[11.5px] text-graphite">
                    <EvidenceMark evidence={comp.evidence} size={8} />
                    <span className="min-w-0 truncate">
                      {comp.value ?? "成分未知"}
                      <span className="text-mute"> · </span>
                      {ATTRIBUTE_LABEL.sheen}
                      {formatAttrValue("sheen", li.item.materials.sheen.value)}
                    </span>
                  </p>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    toggleLock(li.item.id, !li.locked);
                  }}
                  aria-pressed={li.locked}
                  aria-label={li.locked ? `解锁${li.item.name}` : `锁定${li.item.name}`}
                  className={`grid h-10 w-10 place-items-center rounded-full border transition-colors ${
                    li.locked ? "border-ink bg-ink text-paper" : "border-hair-2 text-graphite hover:border-ink"
                  }`}
                >
                  <Icon name={li.locked ? "lock" : "unlock"} size={16} />
                </button>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setSwapSlot(li.slot);
                  }}
                  disabled={li.locked}
                  aria-label={`替换${li.item.name}`}
                  className="grid h-10 w-10 place-items-center rounded-full border border-hair-2 text-ink transition-colors hover:border-ink disabled:opacity-30"
                >
                  <Icon name="swap" size={16} />
                </button>
              </motion.li>
            );
          })}
        </ul>
      </section>

      <section className="mt-6 px-5">
        <div className="rounded-2xl border border-hair bg-card px-4 py-4">
          <div className="flex items-center justify-between">
            <p className="eyebrow">整套检查</p>
            <CheckBadge status={look.check.status} />
          </div>
          <ul className="mt-3 space-y-2.5">
            {look.check.notes.length === 0 && <li className="text-[13px] text-graphite">材质、松量、场合与比例都没有发现问题。</li>}
            {look.check.notes.map((n, i) => (
              <li key={i} className="flex gap-2.5 text-[13px] leading-relaxed">
                <span className="mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full" style={{ background: CHECK[n.status].tone }} />
                <span>{n.text}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="mt-6 px-5">
        <p className="eyebrow mb-2">目标风格 · {look.target_style.label} · 公约 {STYLE_BY_KEY[look.charter.series]?.label} {look.charter.version}</p>
        <MixLine mix={look.target_style.mix} />
        <LookDetails look={look} />
      </section>

      <section className="mt-6 px-5">
        <SaveBar lookId={look.id} />
      </section>

      <SwapSheet look={look} slot={swapSlot} onClose={() => setSwapSlot(null)} onPick={pick} />
      <ModifyBar onSubmit={modify} busy={busy} />
    </div>
  );
}
