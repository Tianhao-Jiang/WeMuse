// Evidence grades are the product's trust signal: always visible, never decorative.
export type Grade = "verified" | "reported" | "community" | "unverified";

export const GRADE_LABEL: Record<Grade, string> = {
  verified: "有出处",
  reported: "媒体报道",
  community: "社区线索",
  unverified: "待证实",
};

const STYLE: Record<Grade, string> = {
  verified: "bg-ink text-white border-ink",
  reported: "border-accent text-accent bg-transparent",
  community: "border-hair-2 text-graphite bg-transparent",
  unverified: "border-transparent text-amber bg-transparent underline decoration-dotted underline-offset-2",
};

export function GradeBadge({ grade, className = "", onDark = false }: { grade: Grade; className?: string; onDark?: boolean }) {
  // On colour posters every grade turns monochrome so it reads on any background.
  const dark = !onDark
    ? ""
    : grade === "verified"
      ? "!bg-white !text-ink !border-white"
      : "!border-white/80 !text-white !bg-black/45 !no-underline";
  return (
    <span
      className={`inline-flex h-[18px] shrink-0 items-center rounded-[2px] border px-1.5 text-[10.5px] font-semibold leading-none ${STYLE[grade]} ${dark} ${className}`}
    >
      {GRADE_LABEL[grade]}
    </span>
  );
}
