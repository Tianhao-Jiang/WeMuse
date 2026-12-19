import Link from "next/link";
import type { FactRef, ItemView } from "@/lib/kb-types";
import { AVAILABILITY_LABEL, formatDate, formatPrice, subLabel } from "@/lib/kb-labels";
import { slugOf } from "@/lib/kb-api";
import { Cite } from "../Bits";
import { GradeBadge } from "../Evidence";

const weakest = (refs: (FactRef | undefined)[]) => {
  const order = ["verified", "reported", "community", "unverified"] as const;
  let worst = -1;
  refs.forEach((r) => r && (worst = Math.max(worst, order.indexOf(r.grade))));
  return worst < 0 ? null : order[worst];
};

/** Spec strip: one row per garment. Brand and price carry their own evidence; appearance gets one grade. */
export function ItemRows({
  items,
  index,
  scope,
  selected,
  onSelect,
}: {
  items: ItemView[];
  index: Record<string, number>;
  scope: string;
  selected?: string | null;
  onSelect?: (id: string) => void;
}) {
  return (
    <ol className="border-t border-ink">
      {items.map((it, i) => {
        const f = it.field_refs;
        const look = weakest([f.category, f.color, f.material, f.details]);
        const lookIds = [f.category, f.color, f.material, f.details, f.subcategory, f.silhouette].flatMap((r) => r?.citation_ids ?? []);
        const isSel = selected === it.id;
        const desc = [it.color, it.material, ...it.details].filter(Boolean).join(" · ");
        return (
          <li key={it.id} className={`border-b border-hair ${isSel ? "bg-accent-soft" : ""}`}>
            <button
              type="button"
              disabled={!onSelect}
              onClick={() => onSelect?.(it.id)}
              className="grid w-full grid-cols-[26px_minmax(0,1fr)] gap-x-2 px-5 py-3.5 text-left disabled:cursor-default"
            >
              <span className="meta pt-[3px] text-mute">{String(i + 1).padStart(2, "0")}</span>
              <span className="min-w-0">
                <span className="flex items-center gap-2">
                  {it.color_hex && <span className="h-3 w-3 shrink-0 rounded-full ring-1 ring-black/10" style={{ background: it.color_hex }} />}
                  <span className="text-[13px] font-semibold">{subLabel(it.category, it.subcategory)}</span>
                  {look && <GradeBadge grade={look} className="ml-auto" />}
                </span>
                {desc && (
                  <span className="mt-1 block text-[12.5px] leading-relaxed text-graphite">
                    {desc}
                    <Cite ids={lookIds} index={index} scope={scope} />
                  </span>
                )}
                <span className="mt-2 flex flex-wrap items-baseline gap-x-2 gap-y-1">
                  {it.brand ? (
                    <Link
                      href={`/brands/${encodeURIComponent(slugOf(it.brand.id))}`}
                      onClick={(e) => e.stopPropagation()}
                      className="brandmark text-[15px] underline decoration-1 underline-offset-[3px] hover:text-accent"
                    >
                      {it.brand.label}
                    </Link>
                  ) : (
                    <span className="text-[12.5px] font-medium text-amber">品牌未公开 · 不替你猜</span>
                  )}
                  {it.brand && f.brand && <GradeBadge grade={f.brand.grade} />}
                  {it.brand && <Cite ids={f.brand?.citation_ids ?? []} index={index} scope={scope} />}
                </span>
                {(it.product_name || it.price || it.availability !== "unknown") && (
                  <span className="mt-1 block text-[12px] text-graphite">
                    {it.product_name && <span className="font-medium text-ink">{it.product_name}</span>}
                    {it.price && (
                      <span className="ml-2 font-mono tnum">
                        {formatPrice(it.price)}
                        {it.price.kind === "reported_equivalent" && <span className="text-mute">（媒体报道价）</span>}
                      </span>
                    )}
                    {it.availability !== "unknown" && (
                      <span className="ml-2">
                        {AVAILABILITY_LABEL[it.availability]}
                        {it.availability_observed_on && <span className="text-mute"> · 截至 {formatDate(it.availability_observed_on)}</span>}
                      </span>
                    )}
                    <Cite ids={[...(f.price?.citation_ids ?? []), ...(f.offer?.citation_ids ?? []), ...(f.product_name?.citation_ids ?? [])]} index={index} scope={scope} />
                  </span>
                )}
              </span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}
