"use client";

import { motion } from "framer-motion";
import { Garment } from "@/components/garments";
import type { Look, LookItem, Slot } from "@/lib/types";
import { SLOT_LABEL } from "@/lib/taxonomy";

type Box = { x: number; y: number; w: number; h: number; z: number; r: number };

// Flat-lay positions in a 100 × 125 frame (4:5). Outerwear anchors the left like a magazine spread,
// separates tuck in on the right, shoes sit low so the eye travels top-left → bottom-right.
const LAYOUT: Record<"full" | "no_outer" | "onepiece" | "onepiece_outer", Partial<Record<Slot, Box>>> = {
  full: {
    outer: { x: 0, y: 2, w: 60, h: 60, z: 3, r: -2.5 },
    top: { x: 46, y: 6, w: 50, h: 50, z: 2, r: 3 },
    bottom: { x: 26, y: 52, w: 52, h: 66, z: 1, r: -1 },
    shoes: { x: 64, y: 92, w: 34, h: 30, z: 4, r: 2 },
  },
  no_outer: {
    top: { x: 4, y: 4, w: 58, h: 58, z: 2, r: -2 },
    bottom: { x: 40, y: 34, w: 56, h: 74, z: 1, r: 1.5 },
    shoes: { x: 6, y: 86, w: 38, h: 34, z: 3, r: -2 },
  },
  onepiece: {
    onepiece: { x: 14, y: 2, w: 66, h: 98, z: 1, r: -1 },
    shoes: { x: 60, y: 88, w: 36, h: 32, z: 3, r: 2 },
  },
  onepiece_outer: {
    outer: { x: 0, y: 4, w: 56, h: 58, z: 3, r: -3 },
    onepiece: { x: 36, y: 2, w: 60, h: 92, z: 1, r: 1.5 },
    shoes: { x: 8, y: 88, w: 36, h: 32, z: 4, r: -2 },
  },
};

type LayoutKey = keyof typeof LAYOUT;

function layoutKeyFor(items: LookItem[]): LayoutKey {
  const has = (s: Slot) => items.some((i) => i.slot === s);
  if (has("onepiece")) return has("outer") ? "onepiece_outer" : "onepiece";
  return has("outer") ? "full" : "no_outer";
}

// Where each piece's number sits, chosen so a neighbour's hem or sleeve never sits on top of it.
type Corner = "tl" | "tr" | "bl" | "br";
const LABEL_CORNER: Partial<Record<LayoutKey, Partial<Record<Slot, Corner>>>> = {
  full: { bottom: "bl" },
  no_outer: { bottom: "br" },
  onepiece_outer: { onepiece: "tr" },
};

function labelPos(b: Box, corner: Corner): React.CSSProperties {
  const x = corner === "tl" || corner === "bl" ? b.x + 3 : b.x + b.w - 11;
  const y = corner === "tl" || corner === "tr" ? b.y + 3 : b.y + b.h - 10;
  return { left: `${x}%`, top: `${(y / 125) * 100}%` };
}

function hashTilt(id: string) {
  let h = 0;
  for (let i = 0; i < id.length; i++) h = (h * 31 + id.charCodeAt(i)) | 0;
  return ((h % 7) - 3) * 0.4;
}

export function LookCollage({
  look,
  animateIn = false,
  numbered = false,
  selectedSlot,
  changedSlots = [],
  onSelect,
  showPalette = true,
  showLock = true,
  className = "",
}: {
  look: Pick<Look, "id" | "items" | "palette" | "core_item_id">;
  animateIn?: boolean;
  numbered?: boolean;
  selectedSlot?: Slot | null;
  changedSlots?: Slot[];
  onSelect?: (slot: Slot) => void;
  showPalette?: boolean;
  showLock?: boolean;
  className?: string;
}) {
  const key = layoutKeyFor(look.items);
  const layout = LAYOUT[key];
  const ordered = [...look.items].sort((a, b) => (layout[a.slot]?.z ?? 0) - (layout[b.slot]?.z ?? 0));
  const numberOf = (slot: Slot) => look.items.findIndex((i) => i.slot === slot) + 1;

  return (
    <div className={`relative aspect-[4/5] w-full overflow-hidden ${className}`}>
      {ordered.map((li, idx) => {
        const b = layout[li.slot];
        if (!b) return null;
        const selected = selectedSlot === li.slot;
        const changed = changedSlots.includes(li.slot);
        const tilt = b.r + hashTilt(li.item.id);
        const style: React.CSSProperties = {
          left: `${b.x}%`,
          top: `${(b.y / 125) * 100}%`,
          width: `${b.w}%`,
          height: `${(b.h / 125) * 100}%`,
          zIndex: selected ? 10 : b.z,
        };
        const body = (
          <motion.div
            key={li.item.id}
            initial={animateIn ? { opacity: 0, y: -18, rotate: tilt - 6, scale: 0.94 } : false}
            animate={{ opacity: 1, y: 0, rotate: tilt, scale: selected ? 1.04 : 1 }}
            transition={{ type: "spring", stiffness: 260, damping: 24, delay: animateIn ? 0.08 + idx * 0.09 : 0 }}
            className="h-full w-full"
          >
            <Garment
              shape={li.item.render.shape}
              texture={li.item.render.texture}
              color={li.item.color.hex}
              pattern={li.item.pattern}
              title={li.item.name}
              className="h-full w-full"
            />
          </motion.div>
        );
        return (
          <div key={li.item.id} className="absolute" style={style}>
            {onSelect ? (
              <button
                type="button"
                onClick={() => onSelect(li.slot)}
                aria-label={`${SLOT_LABEL[li.slot]}：${li.item.name}`}
                aria-pressed={selected}
                className="block h-full w-full rounded-xl outline-offset-[-6px]"
              >
                {body}
              </button>
            ) : (
              body
            )}
            {changed && (
              <motion.span
                aria-hidden
                initial={{ opacity: 0.9, scale: 0.9 }}
                animate={{ opacity: 0, scale: 1.12 }}
                transition={{ duration: 2.4, ease: "easeOut" }}
                className="pointer-events-none absolute inset-[6%] rounded-full border-2 border-lacquer"
              />
            )}
          </div>
        );
      })}
      <div className="pointer-events-none absolute inset-0 z-20">
        {look.items.map((li) => {
          const b = layout[li.slot];
          const locked = showLock && li.locked;
          if (!b || (!numbered && !locked)) return null;
          return (
            <span
              key={li.item.id}
              style={labelPos(b, LABEL_CORNER[key]?.[li.slot] ?? "tl")}
              className={`absolute flex items-center gap-1 rounded-full px-1.5 py-[1px] font-mono text-[9.5px] tnum ${
                locked ? "bg-ink text-paper" : "bg-card/90 text-graphite"
              }`}
            >
              {numbered && String(numberOf(li.slot)).padStart(2, "0")}
              {locked && (
                <svg width="8" height="9" viewBox="0 0 8 9" aria-label="已锁定">
                  <rect x=".5" y="3.8" width="7" height="4.7" rx=".6" fill="currentColor" />
                  <path d="M2 3.8V2.6a2 2 0 014 0v1.2" fill="none" stroke="currentColor" strokeWidth="1" />
                </svg>
              )}
            </span>
          );
        })}
      </div>
      {showPalette && look.palette?.length > 0 && (
        <div className="absolute bottom-3 left-3 flex overflow-hidden rounded-full ring-1 ring-ink/10" aria-label="配色">
          {look.palette.slice(0, 5).map((c) => (
            <span key={c} className="h-2.5 w-4" style={{ background: c }} />
          ))}
        </div>
      )}
    </div>
  );
}

export function GarmentThumb({ item, size = 44 }: { item: LookItem["item"]; size?: number }) {
  return (
    <span
      className="grid shrink-0 place-items-center rounded-lg bg-paper-2/70"
      style={{ width: size, height: size }}
      aria-hidden
    >
      <Garment
        shape={item.render.shape}
        texture={item.render.texture}
        color={item.color.hex}
        pattern={item.pattern}
        shadow={false}
        detail={size < 40 ? "simple" : "full"}
        className="h-[88%] w-[88%]"
      />
    </span>
  );
}
