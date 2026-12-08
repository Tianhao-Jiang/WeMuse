"use client";

import { motion } from "framer-motion";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Alternative, Look, Slot } from "@/lib/types";
import { ATTRIBUTE_LABEL, SLOT_LABEL, formatAttrValue } from "@/lib/taxonomy";
import { CheckBadge, EvidenceLegend, EvidenceMark } from "@/components/ui/Badges";
import { Sheet } from "@/components/ui/Sheet";
import { GarmentThumb } from "./LookCollage";

const RANK = { compatible: 0, conditional_tension: 1, hard_conflict: 2 } as const;

export function SwapSheet({
  look,
  slot,
  onClose,
  onPick,
}: {
  look: Look;
  slot: Slot | null;
  onClose: () => void;
  onPick: (slot: Slot, itemId: string) => Promise<void>;
}) {
  const [alts, setAlts] = useState<Alternative[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [picking, setPicking] = useState<string | null>(null);
  const current = look.items.find((i) => i.slot === slot)?.item;

  useEffect(() => {
    if (!slot) return;
    setAlts(null);
    setError(null);
    api
      .alternatives(look.id, slot)
      .then((a) => setAlts([...a].sort((x, y) => RANK[x.predicted] - RANK[y.predicted])))
      .catch((e) => setError((e as Error).message));
  }, [look.id, slot]);

  return (
    <Sheet open={Boolean(slot)} onClose={onClose} overline={`替换 · ${slot ? SLOT_LABEL[slot] : ""}`} title={current ? `换掉「${current.name}」` : "替换"}>
      <p className="text-[12.5px] leading-relaxed text-graphite">
        每个候选都已和其余单品预检过一遍。换上后会再整套检查一次。
      </p>
      <EvidenceLegend className="mb-3 mt-2" />
      {error && <p className="py-6 text-center text-[13px] text-lacquer">{error}</p>}
      <ul className="space-y-2">
        {alts === null && !error
          ? Array.from({ length: 4 }).map((_, i) => <li key={i} className="skeleton h-[76px] rounded-2xl" />)
          : alts?.map((a, i) => (
              <motion.li key={a.item.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}>
                <button
                  onClick={async () => {
                    if (!slot) return;
                    setPicking(a.item.id);
                    try {
                      await onPick(slot, a.item.id);
                    } finally {
                      setPicking(null);
                    }
                  }}
                  disabled={Boolean(picking)}
                  className={`flex w-full items-start gap-3 rounded-2xl border bg-card p-3 text-left transition-colors hover:border-ink/50 disabled:opacity-60 ${
                    a.predicted === "hard_conflict" ? "border-dashed border-hair-2" : "border-hair"
                  }`}
                >
                  <GarmentThumb item={a.item} size={52} />
                  <span className="min-w-0 flex-1">
                    <span className="flex items-start justify-between gap-2">
                      <span className="text-[14px] font-medium leading-snug">{a.item.name}</span>
                      <CheckBadge status={a.predicted} compact />
                    </span>
                    <span className="mt-1 flex flex-wrap items-center gap-x-2.5 gap-y-0.5 text-[11.5px] text-graphite">
                      {(["composition", "sheen"] as const).map((k) => {
                        const m = a.item.materials[k];
                        return (
                          <span key={k} className="inline-flex items-center gap-1">
                            <EvidenceMark evidence={m.evidence} size={8} />
                            {ATTRIBUTE_LABEL[k]} {k === "composition" ? (m.value ?? "未知") : formatAttrValue(k, m.value)}
                          </span>
                        );
                      })}
                    </span>
                    <span className="mt-1.5 block text-[12.5px] leading-relaxed text-ink-2">{picking === a.item.id ? "正在换上并重新检查…" : a.reason}</span>
                  </span>
                </button>
              </motion.li>
            ))}
      </ul>
    </Sheet>
  );
}
