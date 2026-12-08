import type { CheckStatus, Evidence, Tier } from "@/lib/types";
import { CHECK, EVIDENCE, TIERS } from "@/lib/taxonomy";

/** Evidence marks escalate in certainty: hollow (unknown) → dashed (inferred) → half (described) → solid (verified). */
export function EvidenceMark({ evidence, size = 9 }: { evidence: Evidence; size?: number }) {
  const r = size / 2 - 0.75;
  const c = size / 2;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden className="shrink-0">
      {evidence === "verified" && <circle cx={c} cy={c} r={r} fill="var(--ink)" />}
      {evidence === "user_described" && (
        <>
          <circle cx={c} cy={c} r={r} fill="none" stroke="var(--ink)" strokeWidth="1" />
          <path d={`M${c} ${c - r} A${r} ${r} 0 0 0 ${c} ${c + r} Z`} fill="var(--ink)" />
        </>
      )}
      {evidence === "image_inferred" && (
        <circle cx={c} cy={c} r={r} fill="none" stroke="var(--ink)" strokeWidth="1" strokeDasharray="1.6 1.4" />
      )}
      {evidence === "unknown" && <circle cx={c} cy={c} r={r} fill="none" stroke="var(--mute)" strokeWidth="1" />}
    </svg>
  );
}

export function EvidenceTag({ evidence }: { evidence: Evidence }) {
  return (
    <span
      title={EVIDENCE[evidence].hint}
      className={`inline-flex items-center gap-1 whitespace-nowrap text-[11px] ${evidence === "unknown" ? "text-mute" : "text-graphite"}`}
    >
      <EvidenceMark evidence={evidence} />
      {EVIDENCE[evidence].label}
    </span>
  );
}

/** One-line key for the evidence marks, shown wherever marks appear without text. */
export function EvidenceLegend({ className = "" }: { className?: string }) {
  return (
    <p className={`flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-graphite ${className}`} aria-label="材质证据图例">
      {(Object.keys(EVIDENCE) as Evidence[]).map((e) => (
        <span key={e} className="inline-flex items-center gap-1">
          <EvidenceMark evidence={e} />
          {EVIDENCE[e].label}
        </span>
      ))}
    </p>
  );
}

export function CheckBadge({ status, compact = false }: { status: CheckStatus; compact?: boolean }) {
  const c = CHECK[status];
  return (
    <span
      className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2 py-[3px] text-[11px] font-medium"
      style={{ color: c.tone, borderColor: `color-mix(in srgb, ${c.tone} 35%, transparent)` }}
    >
      <svg width="8" height="8" viewBox="0 0 8 8" aria-hidden>
        {status === "compatible" && <circle cx="4" cy="4" r="3.2" fill="currentColor" />}
        {status === "conditional_tension" && <path d="M4 .8L7.4 7H.6z" fill="currentColor" />}
        {status === "hard_conflict" && <rect x=".8" y=".8" width="6.4" height="6.4" fill="currentColor" />}
      </svg>
      {compact ? c.short : c.label}
    </span>
  );
}

export function TierMark({ tier, className = "" }: { tier: Tier; className?: string }) {
  const t = TIERS[tier];
  return (
    <span className={`eyebrow inline-flex items-center gap-2 ${className}`} style={{ color: t.tone }}>
      <span className="tnum">{t.index}</span>
      <span className="h-px w-4 bg-current opacity-50" />
      <span className="font-sans text-[12px] font-semibold tracking-normal">{t.label}</span>
      <span>{t.en}</span>
    </span>
  );
}
