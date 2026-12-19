import { inkOn, ratios, type Swatch } from "./color";

// The stand-in for a photo: an asymmetric colour-ratio poster with cropped type on top.
// Dominant colour fills the field; the rest stack as a band on the right edge.
export function ColorPoster({
  swatches,
  headline,
  kicker,
  meta,
  badge,
  className = "",
  size = "md",
  lines,
}: {
  swatches: Swatch[];
  headline: string;
  kicker?: string;
  meta?: string;
  badge?: React.ReactNode;
  className?: string;
  size?: "sm" | "md" | "lg";
  /** Optional index lines (e.g. "01 短连衣裙 · KATHY ATELIER") printed above the headline, lookbook style. */
  lines?: string[];
}) {
  const r = ratios(swatches);
  const base = r[0];
  const rest = r.slice(1);
  const fg = inkOn(base.hex);
  const head = size === "lg" ? "text-[44px]" : size === "md" ? "text-[30px]" : "text-[21px]";
  return (
    <div
      className={`relative isolate flex overflow-hidden rounded-[2px] ${className}`}
      style={{ background: base.hex, color: fg }}
      aria-label={`配色 ${r.map((s) => `${s.label ?? s.hex} ${Math.round(s.pct)}%`).join("，")}`}
    >
      {/* Header spans the full poster (across the colour band) so date and badge always share one row. */}
      <div className="absolute inset-x-0 top-0 z-10 flex items-start justify-between gap-2 p-3.5">
        {kicker ? <p className={`meta min-w-0 opacity-85 ${size === "sm" ? "truncate" : "line-clamp-2"}`}>{kicker}</p> : <span />}
        {badge && <span className="shrink-0">{badge}</span>}
      </div>
      <div className="relative flex min-w-0 flex-1 flex-col justify-end p-3.5">
        {lines && lines.length > 0 && (
          <ul className="mb-3 space-y-0.5">
            {lines.slice(0, 5).map((l, i) => (
              <li key={i} className="meta truncate opacity-85">
                {String(i + 1).padStart(2, "0")} {l}
              </li>
            ))}
          </ul>
        )}
        <p className={`brandmark break-words ${head} leading-[0.9]`}>{headline}</p>
        {meta && <p className="meta mt-2 truncate opacity-75">{meta}</p>}
      </div>
      {rest.length > 0 && (
        <div className="flex w-[22%] min-w-[28px] flex-col">
          {rest.map((s, i) => (
            <div key={`${s.hex}-${i}`} style={{ background: s.hex, flexGrow: s.pct }} className="min-h-[10px]" />
          ))}
        </div>
      )}
    </div>
  );
}

/** Thin horizontal ratio bar, used under breakdown headers. */
export function RatioBar({ swatches, className = "" }: { swatches: Swatch[]; className?: string }) {
  const r = ratios(swatches);
  return (
    <div className={`flex h-2.5 w-full overflow-hidden rounded-[1px] ring-1 ring-black/5 ${className}`}>
      {r.map((s, i) => (
        <div key={`${s.hex}-${i}`} style={{ background: s.hex, width: `${s.pct}%` }} title={s.label} />
      ))}
    </div>
  );
}
