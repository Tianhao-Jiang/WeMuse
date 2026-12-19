"use client";

import { useState } from "react";

/** The one input that matters. Enter submits; the camera opens image parsing on /ask. */
export function AskBox({
  onSubmit,
  onImage,
  placeholder = "问穿法、场合或示例品牌",
  busy = false,
  autoFocus = false,
  compact = false,
}: {
  onSubmit: (q: string) => void;
  onImage?: () => void;
  placeholder?: string;
  busy?: boolean;
  autoFocus?: boolean;
  compact?: boolean;
}) {
  const [q, setQ] = useState("");
  const submit = () => {
    const t = q.trim();
    if (!t || busy) return;
    onSubmit(t);
    setQ("");
  };
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
      className={`flex items-center gap-1 rounded-[2px] border-2 border-ink bg-card ${compact ? "h-12 pl-3 pr-1" : "h-14 pl-4 pr-1.5"}`}
    >
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder={placeholder}
        autoFocus={autoFocus}
        enterKeyHint="search"
        maxLength={500}
        aria-label="提问"
        className="min-w-0 flex-1 bg-transparent text-[15px] font-medium outline-none placeholder:font-normal placeholder:text-faint"
      />
      {onImage && (
        <button type="button" onClick={onImage} aria-label="拍照找款" className="hit relative flex h-10 w-10 items-center justify-center text-graphite hover:text-ink">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
            <path d="M4 8.5h3l1.6-2.5h6.8L17 8.5h3V19H4z" />
            <circle cx="12" cy="13" r="3.4" />
          </svg>
        </button>
      )}
      <button
        type="submit"
        disabled={!q.trim() || busy}
        aria-label="提问"
        className={`flex items-center justify-center rounded-[2px] bg-ink font-semibold text-white transition-colors disabled:bg-hair-2 ${compact ? "h-10 min-w-11 px-3 text-[13px]" : "h-10 min-w-11 px-4 text-[14px]"}`}
      >
        {busy ? "…" : "查"}
      </button>
    </form>
  );
}
