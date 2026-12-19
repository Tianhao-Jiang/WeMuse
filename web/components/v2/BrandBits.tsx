import Link from "next/link";
import type { BrandSummary, StyleAxis } from "@/lib/kb-types";
import { axisLabel, countryLabel, formatCnyBand } from "@/lib/kb-labels";
import { slugOf } from "@/lib/kb-api";

export function TierPips({ tier, onDark = false }: { tier: number | null; onDark?: boolean }) {
  if (!tier) return <span className="meta opacity-60">TIER ?</span>;
  return (
    <span className="inline-flex items-center gap-1" aria-label={`价位档 ${tier}/5`}>
      <span className="meta">T{tier}</span>
      <span className="flex gap-[2px]">
        {[1, 2, 3, 4, 5].map((i) => (
          <span key={i} className={`h-2 w-[5px] ${i <= tier ? (onDark ? "bg-white" : "bg-ink") : onDark ? "bg-white/20" : "bg-hair-2"}`} />
        ))}
      </span>
    </span>
  );
}

export function BrandRow({ brand, note, right }: { brand: BrandSummary; note?: string; right?: React.ReactNode }) {
  return (
    <Link href={`/brands/${encodeURIComponent(slugOf(brand.id))}`} className="flex items-center gap-3 border-b border-hair px-5 py-3.5 hover:bg-card">
      <div className="min-w-0 flex-1">
        <p className="brandmark truncate text-[17px]">{brand.name}</p>
        <p className="mt-1 truncate text-[12px] text-mute">
          {[brand.name_zh, countryLabel(brand.country), brand.price_band_cny ? formatCnyBand(brand.price_band_cny) : null].filter(Boolean).join(" · ")}
        </p>
        {(note || brand.top_style_tags.length > 0) && (
          <p className="mt-1 truncate text-[12px] text-graphite">{note ?? brand.top_style_tags.slice(0, 3).map(axisLabel).join(" / ")}</p>
        )}
      </div>
      {right ?? <TierPips tier={brand.tier} />}
      <span aria-hidden className="-ml-1 text-[13px] text-faint">→</span>
    </Link>
  );
}

export function BrandChip({ brand }: { brand: BrandSummary }) {
  return (
    <Link
      href={`/brands/${encodeURIComponent(slugOf(brand.id))}`}
      className="flex min-w-[132px] flex-col justify-between gap-3 rounded-[2px] border border-hair bg-card p-3 hover:border-ink"
    >
      <p className="brandmark line-clamp-2 text-[15px]">{brand.name}</p>
      <div className="flex items-center justify-between">
        <span className="truncate text-[11px] text-mute">{brand.top_style_tags.slice(0, 1).map(axisLabel)[0] ?? countryLabel(brand.country)}</span>
        <TierPips tier={brand.tier} />
      </div>
    </Link>
  );
}

export function StyleBars({ vec, max = 5 }: { vec: Partial<Record<StyleAxis, number>>; max?: number }) {
  const rows = Object.entries(vec)
    .filter(([, v]) => (v ?? 0) > 0)
    .sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0))
    .slice(0, max);
  if (!rows.length) return <p className="text-[13px] text-mute">还没有足够的样本给它画风格向量。</p>;
  return (
    <div className="space-y-2.5">
      {rows.map(([k, v]) => (
        <div key={k} className="grid grid-cols-[88px_1fr_34px] items-center gap-3">
          <span className="truncate text-[12.5px] font-medium">{axisLabel(k)}</span>
          <span className="relative h-[6px] bg-paper-2">
            <span className="absolute inset-y-0 left-0 bg-ink" style={{ width: `${Math.round((v ?? 0) * 100)}%` }} />
          </span>
          <span className="meta text-right text-mute">{(v ?? 0).toFixed(2)}</span>
        </div>
      ))}
    </div>
  );
}
