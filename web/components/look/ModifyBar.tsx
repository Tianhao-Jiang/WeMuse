"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useState } from "react";
import type { ModifyResponse } from "@/lib/types";
import { SCOPE_LABEL, SLOT_LABEL } from "@/lib/taxonomy";
import { Icon } from "@/components/ui/Icon";
import { SHAPE_META } from "@/components/garments";

const SUGGESTIONS = ["保留外套，换成适合通勤的鞋", "暖和一点", "不要黑色", "裤子换成浅色", "正式一点，要去面试"];

const CONSTRAINT_LABEL: Record<string, string> = {
  commute: "通勤", date: "约会", concert: "演唱会", interview: "面试", weekend: "周末", travel: "旅行", party: "派对", campus: "校园",
};

const UP = (v: string) => v === "up" || v === "high" || v.startsWith("+");
const SILHOUETTE_LABEL: Record<string, string> = {
  relaxed: "宽松", oversized: "廓形", fitted: "修身", straight: "直身", wide: "阔版", cropped: "短款", a_line: "A 字",
};
const MATERIAL_LABEL: Record<string, string> = {
  wool: "羊毛", knit: "针织", satin: "缎面", denim: "牛仔", leather: "皮革", cotton: "棉", linen: "亚麻",
  nylon: "尼龙", tweed: "粗花呢", corduroy: "灯芯绒", sheer: "透纱", suede: "绒面", jersey: "平纹针织",
};

function constraintText(c: string) {
  const [k, v] = c.includes(":") ? (c.split(":", 2) as [string, string]) : ["", c];
  if (k === "scene") return CONSTRAINT_LABEL[v] ?? v;
  if (k === "color") return `颜色 ${v}`;
  if (k === "avoid_color") return `不要${v}`;
  if (k === "warmth") return UP(v) ? "更暖" : "凉快一点";
  if (k === "formality") return UP(v) ? "更正式" : "随意一点";
  if (k === "sheen") return UP(v) ? "亮一点" : "低调一点";
  if (k === "silhouette") return SILHOUETTE_LABEL[v] ?? v;
  if (k === "shape") return SHAPE_META[v as keyof typeof SHAPE_META]?.label ?? v;
  if (k === "material" || k === "texture") return MATERIAL_LABEL[v] ?? v;
  return /^[a-z_]+$/.test(v) ? "" : v;
}

export function Interpretation({ data }: { data: ModifyResponse["interpretation"] }) {
  return (
    <div className="flex flex-wrap items-center gap-1.5 text-[12px]">
      <span className="eyebrow mr-0.5">理解为</span>
      {data.keep.map((s) => (
        <span key={"k" + s} className="inline-flex items-center gap-1 rounded-full bg-ink px-2.5 py-1 text-paper">
          <Icon name="lock" size={11} />
          保留{SLOT_LABEL[s]}
        </span>
      ))}
      {data.change.map((c, i) => (
        <span key={"c" + i} className="inline-flex items-center gap-1 rounded-full border border-ink px-2.5 py-1">
          <Icon name="swap" size={11} />
          换{SLOT_LABEL[c.slot]}
          {c.constraints.map(constraintText).filter(Boolean).length > 0 && (
            <span className="text-graphite">· {c.constraints.map(constraintText).filter(Boolean).join(" · ")}</span>
          )}
        </span>
      ))}
      {data.memory && (
        <span className="inline-flex items-center gap-1 rounded-full bg-paper-2 px-2.5 py-1 text-graphite">
          记住：{data.memory.text}（{SCOPE_LABEL[data.memory.scope].label}）
        </span>
      )}
    </div>
  );
}

export function ModifyBar({ onSubmit, busy }: { onSubmit: (text: string) => Promise<boolean>; busy: boolean }) {
  const [text, setText] = useState("");
  const [focus, setFocus] = useState(false);

  async function send(t: string) {
    const v = t.trim();
    if (!v || busy) return;
    const ok = await onSubmit(v);
    if (ok) setText("");
  }

  return (
    <div className="fixed bottom-0 left-1/2 z-30 w-full max-w-[440px] -translate-x-1/2 border-t border-hair bg-paper/95 px-4 pb-[max(12px,env(safe-area-inset-bottom))] pt-2.5 backdrop-blur-md">
      <AnimatePresence initial={false}>
        {(focus || !text) && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="no-scrollbar -mx-4 flex gap-1.5 overflow-x-auto px-4 pb-2"
          >
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => send(s)}
                disabled={busy}
                className="hit relative h-8 shrink-0 rounded-full border border-hair-2 px-3 text-[12px] text-ink-2 transition-colors hover:border-ink disabled:opacity-40"
              >
                {s}
              </button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(text);
        }}
        className="flex items-center gap-2"
      >
        <label className="sr-only" htmlFor="modify-input">
          用一句话修改这套搭配
        </label>
        <input
          id="modify-input"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onFocus={() => setFocus(true)}
          onBlur={() => setFocus(false)}
          placeholder="用一句话改：保留外套，换成适合通勤的鞋"
          className="h-11 min-w-0 flex-1 rounded-full border border-hair-2 bg-card px-4 text-[14px] outline-none placeholder:text-mute focus:border-ink focus-visible:outline-none"
          enterKeyHint="send"
        />
        <button
          type="submit"
          disabled={!text.trim() || busy}
          aria-label="发送修改"
          className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-ink text-paper transition-transform active:scale-95 disabled:bg-ink/25"
        >
          {busy ? (
            <motion.span className="h-4 w-4 rounded-full border-[1.5px] border-paper border-t-transparent" animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 0.8, ease: "linear" }} />
          ) : (
            <Icon name="arrow-up" size={18} />
          )}
        </button>
      </form>
    </div>
  );
}
