import { useState } from "react";
import { Icon } from "@/components/ui/Icon";
import type { ScanStyling } from "@/lib/kb-types";

export function Styling({ data, anchor, hex }: {
  data: ScanStyling; anchor: string; hex: string;
}) {
  const [active, setActive] = useState(0);
  const [swapped, setSwapped] = useState(false);
  const look = data.looks[active];
  const last = look.pieces.length - 1;
  const pieces = [...look.pieces.slice(0, last), swapped ? look.swap : look.pieces[last]];
  const band = (items: typeof pieces, highlight = false) => (
    <div className={swapped ? "flex h-6 gap-0.5" : "flex h-9 gap-0.5"}>
      {[{ hex, name: anchor }, ...items].map(({ hex, name }, i) =>
        <span key={i} title={name} style={{ backgroundColor: hex, flex: i === 0 ? 4 : i === items.length ? 1.5 : 2.5 }}
          className={highlight && i === pieces.length
              ? "border border-ink outline outline-1 -outline-offset-[3px] outline-white"
              : "border border-black/15"} />)}
    </div>
  );
  return (
    <section aria-label="风格与搭配" className="mt-5">
      <header className="flex flex-wrap items-baseline gap-x-3 border-t border-ink pt-4">
        <h2 className="cn-title text-[21px]">{data.style}</h2>
        <span className="meta text-graphite">风格拆解</span>
      </header>
      <p className="mt-2 text-[14px] leading-[1.75]">{data.cut}{data.focus}</p>
      <h2 className="cn-title mt-5 text-base">搭配推荐</h2>
      <div className="mt-1 flex" role="group" aria-label="选择穿法">
        {data.looks.map((l, i) =>
          <button key={l.title} aria-pressed={active === i}
            className="flex min-h-11 flex-1 items-center gap-2 border-b border-hair-2 text-[14px] text-graphite aria-pressed:border-b-2 aria-pressed:border-ink aria-pressed:font-semibold aria-pressed:text-ink"
            onClick={() => { if (i !== active) { setActive(i); setSwapped(false); } }}>
            <span className="meta">{i === 0 ? "01" : "02"}</span>{l.title}
          </button>)}
      </div>
      <div aria-live="polite">
        <div aria-label="搭配色板" className="mt-4">
          {swapped ? <div className="grid grid-cols-[auto_1fr] items-center gap-1.5 text-xs text-graphite">
            <span>原搭</span>{band(look.pieces)}
            <span>替换</span>{band(pieces, true)}
          </div> : band(pieces)}
        </div>
        <ul className="mt-3 grid gap-2 text-[13px]">
          {pieces.map((piece, i) =>
            <li key={i} className="flex items-start gap-2">
              <span style={{backgroundColor: piece.hex}} className="mt-[5px] size-2.5 shrink-0 rounded-full border border-black/20" />
              {i === last && swapped ? <span>
                <del className="text-graphite">{look.pieces[last].name}</del>{" → "}
                <span className="inline-block font-semibold text-ink max-[359px]:block">{piece.name}</span>
              </span> : piece.name}
            </li>)}
        </ul>
        <p className="mt-3 text-pretty text-[14px] leading-[1.7] max-[359px]:text-balance">{swapped ? look.compare : look.reason}</p>
      </div>
      <button type="button" aria-pressed={swapped} onClick={() => setSwapped(!swapped)}
        className="mt-4 flex min-h-12 w-full items-center justify-between gap-3 rounded-[2px] border border-ink/10 bg-accent-soft px-3 py-2 text-left text-[13px] hover:border-ink/40 aria-pressed:bg-ink/[0.07] active:border-ink">
        <span className="shrink-0 text-xs text-graphite">对比练习</span>
        <span className="flex items-center gap-1.5 text-right font-medium text-ink">
          {swapped ? "换回原搭" : "换成" + look.swap.name}
          <Icon name="swap" size={19} strokeWidth={1.7} className="shrink-0" />
        </span>
      </button>
    </section>
  );
}
