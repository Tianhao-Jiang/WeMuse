import Link from "next/link";
import type { LookCard } from "@/lib/kb-types";
import { formatDate, sceneLabel } from "@/lib/kb-labels";
import { slugOf } from "@/lib/kb-api";
import { ColorPoster } from "./ColorPoster";
import { GradeBadge } from "./Evidence";

/** Feed tile for a real-world outfit: colour poster on top, a two-line caption under it. */
export function LookTile({ look, size = "md" }: { look: LookCard; size?: "md" | "lg" }) {
  const brandLine = look.brands.map((b) => b.label).join(" · ");
  return (
    <Link href={`/outfits/${encodeURIComponent(slugOf(look.id))}`} className="group block">
      <ColorPoster
        swatches={look.swatches}
        headline={look.person_label}
        kicker={size === "lg" ? [formatDate(look.date), sceneLabel(look.scene)].filter(Boolean).join(" · ") : formatDate(look.date) || sceneLabel(look.scene)}
        meta={brandLine || "品牌待证实"}
        badge={<GradeBadge grade={look.verification} onDark />}
        size={size === "lg" ? "lg" : "sm"}
        className={size === "lg" ? "aspect-[4/3.4]" : "aspect-[4/5]"}
      />
      <p className="mt-2 line-clamp-2 text-[13.5px] font-semibold leading-snug group-hover:underline">{look.title}</p>
      {look.event_label && <p className="mt-0.5 truncate text-[11.5px] text-mute">{look.event_label}</p>}
    </Link>
  );
}
