"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { SavedState } from "@/lib/types";
import { Icon } from "@/components/ui/Icon";
import { toast } from "@/components/ui/Toast";

const ACTIONS: { state: SavedState; label: string; on: string; icon: "heart" | "calendar" | "check" }[] = [
  { state: "favorite", label: "收藏", on: "已收藏", icon: "heart" },
  { state: "plan", label: "计划穿", on: "已计划", icon: "calendar" },
  { state: "worn", label: "穿过了", on: "已穿过", icon: "check" },
];

const NONE: SavedState[] = [];

/** Favourite, plan-to-wear and worn are separate signals (SPEC): toggling one never implies another. */
export function SaveBar({ lookId, compact = false }: { lookId: string; compact?: boolean }) {
  const states = useStore((s) => s.saved[lookId] ?? NONE);
  const setSaved = useStore((s) => s.setSaved);
  const [busy, setBusy] = useState<SavedState | null>(null);

  async function toggle(state: SavedState) {
    const on = states.includes(state);
    if (on && state !== "favorite") {
      toast(state === "plan" ? "已记在「我的 · 计划穿」里" : "这次实穿已经记下，可在「我的 · 穿过」查看");
      return;
    }
    setBusy(state);
    const next = on ? states.filter((s) => s !== state) : [...states, state];
    setSaved(lookId, next);
    try {
      await api.interact(lookId, on ? "unfavorite" : state);
      if (!on) {
        toast(
          state === "favorite" ? "收进「我的 · 收藏」" : state === "plan" ? "记下了，计划穿这套" : "记一次实穿，下次推荐会参考",
        );
      }
    } catch (e) {
      setSaved(lookId, states);
      toast((e as Error).message, "lacquer");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className={`grid grid-cols-3 ${compact ? "gap-1.5" : "gap-2"}`}>
      {ACTIONS.map((a) => {
        const on = states.includes(a.state);
        return (
          <button
            key={a.state}
            type="button"
            onClick={() => toggle(a.state)}
            disabled={busy === a.state}
            aria-pressed={on}
            className={`flex h-10 items-center justify-center gap-1.5 rounded-full border text-[12.5px] transition-colors duration-200 ${
              on ? "border-ink bg-ink text-paper" : "border-hair-2 text-ink hover:border-ink/60"
            }`}
          >
            <Icon name={a.icon === "heart" && on ? "heart-fill" : a.icon} size={15} />
            {on ? a.on : a.label}
          </button>
        );
      })}
    </div>
  );
}
