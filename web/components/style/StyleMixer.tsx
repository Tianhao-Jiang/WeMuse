"use client";

import { useCallback, useRef } from "react";
import type { StyleKey, StyleMix } from "@/lib/types";
import { STYLE_BY_KEY, inkOn } from "@/lib/taxonomy";

const MIN = 0.05;

/** Rebalance: set one style's share and spread the difference across the others in proportion. */
export function rebalance(mix: StyleMix, keys: StyleKey[], key: StyleKey, value: number): StyleMix {
  const v = Math.min(1 - MIN * (keys.length - 1), Math.max(MIN, value));
  const others = keys.filter((k) => k !== key);
  const otherTotal = others.reduce((s, k) => s + (mix[k] ?? 0), 0);
  const remaining = 1 - v;
  const next: StyleMix = { [key]: v };
  others.forEach((k) => {
    const share = otherTotal > 0 ? (mix[k] ?? 0) / otherTotal : 1 / others.length;
    next[k] = Math.max(MIN, remaining * share);
  });
  const sum = keys.reduce((s, k) => s + (next[k] ?? 0), 0);
  keys.forEach((k) => (next[k] = (next[k] ?? 0) / sum));
  return next;
}

export function evenMix(keys: StyleKey[], prev?: StyleMix): StyleMix {
  const kept = keys.filter((k) => (prev?.[k] ?? 0) > 0);
  if (prev && kept.length === keys.length) {
    const sum = keys.reduce((s, k) => s + (prev[k] ?? 0), 0);
    return Object.fromEntries(keys.map((k) => [k, (prev[k] ?? 0) / sum]));
  }
  return Object.fromEntries(keys.map((k) => [k, 1 / keys.length]));
}

/**
 * Two ways to set ratios, kept in sync: drag the seams on the stacked bar (trades share between
 * neighbours, like moving a divider on a tape), or use per-style sliders (rebalances everyone else).
 */
export function StyleMixer({
  keys,
  mix,
  onChange,
}: {
  keys: StyleKey[];
  mix: StyleMix;
  onChange: (m: StyleMix) => void;
}) {
  const barRef = useRef<HTMLDivElement>(null);
  const values = keys.map((k) => mix[k] ?? 0);
  const cumulative = values.reduce<number[]>((acc, v, i) => [...acc, (acc[i - 1] ?? 0) + v], []);

  const dragSeam = useCallback(
    (seam: number, clientX: number) => {
      const el = barRef.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const x = Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
      const left = keys[seam];
      const right = keys[seam + 1];
      const start = seam === 0 ? 0 : cumulative[seam - 1];
      const pair = (mix[left] ?? 0) + (mix[right] ?? 0);
      const newLeft = Math.min(pair - MIN, Math.max(MIN, x - start));
      onChange({ ...mix, [left]: newLeft, [right]: pair - newLeft });
    },
    [keys, cumulative, mix, onChange],
  );

  const startDrag = (seam: number) => (e: React.PointerEvent) => {
    e.preventDefault();
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
    const move = (ev: PointerEvent) => dragSeam(seam, ev.clientX);
    const up = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
  };

  const nudgeSeam = (seam: number) => (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    const rect = barRef.current?.getBoundingClientRect();
    if (!rect) return;
    const delta = e.key === "ArrowLeft" ? -0.02 : 0.02;
    dragSeam(seam, rect.left + (cumulative[seam] + delta) * rect.width);
  };

  return (
    <div>
      <div className="relative select-none touch-none">
        <div ref={barRef} className="flex h-[72px] overflow-hidden rounded-2xl ring-1 ring-ink/10">
          {keys.map((k, i) => {
            const s = STYLE_BY_KEY[k];
            const pct = Math.round(values[i] * 100);
            return (
              <div
                key={k}
                className="relative flex min-w-0 flex-col justify-between overflow-hidden px-3 py-2"
                style={{ width: `${values[i] * 100}%`, background: s.chart, color: inkOn(s.chart) }}
              >
                <span className={`truncate text-[11px] font-medium ${values[i] < 0.14 ? "invisible" : ""}`}>{s.label}</span>
                <span className={`display tnum leading-none ${values[i] < 0.22 ? "text-[20px]" : "text-[28px]"}`}>{pct}</span>
              </div>
            );
          })}
        </div>
        {keys.slice(0, -1).map((k, i) => (
          <button
            key={k}
            type="button"
            role="slider"
            aria-label={`${STYLE_BY_KEY[k].label} 与 ${STYLE_BY_KEY[keys[i + 1]].label} 的分界`}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(cumulative[i] * 100)}
            onPointerDown={startDrag(i)}
            onKeyDown={nudgeSeam(i)}
            className="group absolute top-[-6px] z-10 flex h-[84px] w-8 -translate-x-1/2 cursor-ew-resize justify-center"
            style={{ left: `${cumulative[i] * 100}%` }}
          >
            <span className="h-full w-[2px] rounded-full bg-paper shadow-[0_0_0_1px_rgba(20,20,20,0.35)] transition-transform group-active:scale-x-150" />
            <span className="absolute top-1/2 grid h-6 w-4 -translate-y-1/2 place-items-center rounded-full bg-paper shadow-[0_1px_3px_rgba(0,0,0,0.25)] ring-1 ring-ink/30">
              <span className="h-2.5 w-px bg-ink/50" />
            </span>
          </button>
        ))}
      </div>
      <p className="mt-2 text-[11.5px] text-mute">拖动色块之间的分界，或用下面的滑杆微调。总和始终是 100%。</p>

      <ul className="mt-5 space-y-1">
        {keys.map((k, i) => {
          const s = STYLE_BY_KEY[k];
          const pct = Math.round(values[i] * 100);
          const max = Math.max(5, 100 - 5 * (keys.length - 1));
          const fill = ((pct - 5) / Math.max(1, max - 5)) * 100;
          return (
            <li key={k} className="grid grid-cols-[88px_1fr_40px] items-center gap-3">
              <span className="flex items-center gap-2 text-[13px]">
                <span className="h-2.5 w-2.5 rounded-full" style={{ background: s.chart }} />
                {s.label}
              </span>
              <input
                type="range"
                min={5}
                max={max}
                value={pct}
                aria-label={`${s.label} 占比`}
                onChange={(e) => onChange(rebalance(mix, keys, k, Number(e.target.value) / 100))}
                className="muse-range"
                style={{ ["--pct" as string]: `${fill}%`, ["--track-fill" as string]: s.chart }}
              />
              <span className="tnum text-right font-mono text-[12px]">{pct}%</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

export function StylePicker({
  selected,
  onToggle,
  max = 5,
}: {
  selected: StyleKey[];
  onToggle: (k: StyleKey) => void;
  max?: number;
}) {
  const all = Object.values(STYLE_BY_KEY);
  return (
    <ul className="grid grid-cols-2 gap-2.5">
      {all.map((s) => {
        const on = selected.includes(s.key);
        const disabled = !on && selected.length >= max;
        const order = selected.indexOf(s.key);
        return (
          <li key={s.key}>
            <button
              type="button"
              onClick={() => onToggle(s.key)}
              disabled={disabled}
              aria-pressed={on}
              className={`relative w-full overflow-hidden rounded-2xl border p-3 text-left transition-all duration-200 ${
                on ? "border-ink bg-card shadow-[0_8px_24px_-16px_rgba(20,20,20,0.5)]" : "border-hair bg-card/50 hover:border-ink/40"
              } ${disabled ? "opacity-35" : ""}`}
            >
              <div className="flex h-9 overflow-hidden rounded-lg">
                {s.swatch.map((c) => (
                  <span key={c} className="flex-1" style={{ background: c }} />
                ))}
              </div>
              <div className="mt-2.5 flex items-baseline justify-between gap-2">
                <span className="shrink-0 text-[14px] font-medium">{s.label}</span>
                <span className="display truncate text-[13px] italic text-graphite">{s.en}</span>
              </div>
              <p className="mt-1 line-clamp-2 min-h-[34px] text-[11.5px] leading-[1.45] text-graphite">{s.blurb}</p>
              {on && (
                <span className="absolute right-2 top-2 grid h-5 w-5 place-items-center rounded-full bg-ink font-mono text-[10px] text-paper">
                  {order + 1}
                </span>
              )}
            </button>
          </li>
        );
      })}
    </ul>
  );
}
