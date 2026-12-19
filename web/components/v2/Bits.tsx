"use client";

import Link from "next/link";
import { useState } from "react";
import { toast } from "@/components/ui/Toast";

/** Mono kicker + bold Chinese title. Used for every section so pages read like an index. */
export function SectionHead({ kicker, title, action, className = "" }: { kicker: string; title?: string; action?: React.ReactNode; className?: string }) {
  return (
    <div className={`flex items-end justify-between gap-3 px-5 ${className}`}>
      <div className="min-w-0">
        <p className="meta text-mute">{kicker}</p>
        {title && <h2 className="cn-title mt-1 text-[19px]">{title}</h2>}
      </div>
      {action}
    </div>
  );
}

export function MoreLink({ href, children = "全部" }: { href: string; children?: React.ReactNode }) {
  return (
    <Link href={href} className="meta shrink-0 text-ink underline decoration-1 underline-offset-4 hover:text-accent">
      {children} →
    </Link>
  );
}

/** Citation marker: [3]. Rendered as spans (not <a>) so it can sit inside links and buttons; tapping scrolls to the source list. */
export function Cite({ ids, index, scope, onDark = false }: { ids: string[]; index: Record<string, number>; scope?: string; onDark?: boolean }) {
  const nums = [...new Set(ids.map((id) => index[id]).filter((n): n is number => typeof n === "number"))].sort((a, b) => a - b);
  if (!nums.length) return null;
  const go = (e: React.SyntheticEvent, n: number) => {
    e.preventDefault();
    e.stopPropagation();
    const target = document.getElementById(`${scope ?? "src"}-${n}`);
    if (!target) return;
    // Sources past the first few are collapsed; open the list before scrolling to one of them.
    const row = target.closest("li");
    if (row && row.offsetParent === null) {
      row.dispatchEvent(new CustomEvent("wemuse:reveal-source", { bubbles: true }));
      requestAnimationFrame(() => target.scrollIntoView({ behavior: "smooth", block: "center" }));
      return;
    }
    target.scrollIntoView({ behavior: "smooth", block: "center" });
  };
  return (
    <span className="ml-1 inline-flex gap-0.5 align-[1px]">
      {nums.slice(0, 4).map((n) => (
        <span
          key={n}
          role="link"
          tabIndex={0}
          aria-label={`来源 ${n}`}
          onClick={(e) => go(e, n)}
          onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && go(e, n)}
          className={`meta cursor-pointer rounded-[2px] px-1 py-[1px] text-[9.5px] hover:bg-accent hover:text-white ${onDark ? "bg-white/15 text-white/80" : "bg-paper-2 text-graphite"}`}
        >
          {n}
        </span>
      ))}
    </span>
  );
}

export function CopyChip({ text, label }: { text: string; label?: string }) {
  const [done, setDone] = useState(false);
  return (
    <button
      type="button"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setDone(true);
          toast("搜词已复制");
          setTimeout(() => setDone(false), 1400);
        } catch {
          toast("复制失败，长按手动选择");
        }
      }}
      className="group flex w-full items-center justify-between gap-2 rounded-[2px] border border-dashed border-hair-2 bg-card px-3 py-2 text-left hover:border-accent"
    >
      <span className="min-w-0">
        {label && <span className="meta mr-2 text-mute">{label}</span>}
        <span className="font-mono text-[12.5px] text-ink">{text}</span>
      </span>
      <span className={`meta shrink-0 ${done ? "text-accent" : "text-mute group-hover:text-accent"}`}>{done ? "已复制" : "复制"}</span>
    </button>
  );
}

export function Tag({ children, tone = "line" }: { children: React.ReactNode; tone?: "line" | "ink" | "accent" | "soft" }) {
  const cls =
    tone === "ink"
      ? "bg-ink text-white border-ink"
      : tone === "accent"
        ? "bg-accent text-white border-accent"
        : tone === "soft"
          ? "bg-paper-2 text-graphite border-transparent"
          : "border-hair-2 text-graphite";
  return <span className={`inline-flex h-6 items-center whitespace-nowrap rounded-[2px] border px-2 text-[11.5px] font-medium ${cls}`}>{children}</span>;
}

export function Skel({ className = "" }: { className?: string }) {
  return <div className={`skeleton rounded-[2px] ${className}`} />;
}

export function TopBar({ title, back = true, right }: { title?: string; back?: boolean; right?: React.ReactNode }) {
  return (
    <div className="sticky top-0 z-30 flex h-12 items-center justify-between border-b border-hair bg-paper/95 px-3 backdrop-blur-md">
      {back ? (
        <button type="button" onClick={() => (history.length > 1 ? history.back() : (location.href = "/"))} className="hit relative flex h-9 w-9 items-center justify-center" aria-label="返回">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M15 5l-7 7 7 7" /></svg>
        </button>
      ) : (
        <Link href="/" className="brandmark px-2 text-[15px]">WEMUSE.</Link>
      )}
      {title && <p className="meta min-w-0 flex-1 truncate px-2 text-center text-ink">{title}</p>}
      <div className="flex min-w-9 justify-end">{right}</div>
    </div>
  );
}
