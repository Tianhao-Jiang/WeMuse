"use client";

import { useEffect, useState } from "react";
import { kb } from "@/lib/kb-api";
import type { LookCard } from "@/lib/kb-types";
import { LookTile } from "@/components/v2/LookTile";
import { Skel, TopBar } from "@/components/v2/Bits";
import { ErrorState } from "@/components/ui/Primitives";

export default function OutfitsPage() {
  const [data, setData] = useState<LookCard[] | null>(null);
  const [cursor, setCursor] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    kb.looks({ limit: 24 })
      .then((p) => {
        setData(p.data);
        setCursor(p.next_cursor);
      })
      .catch((e) => setError((e as Error).message));
  }, []);
  return (
    <div className="pb-10">
      <TopBar title="LATEST · 最新收录" />
      <div className="px-5 pt-5">
        <h1 className="cn-title text-[24px]">示例造型，按日期排列</h1>
        <p className="mt-1 text-[12.5px] text-graphite">每一套都附来源与证据等级。</p>
      </div>
      {error && <div className="mt-8"><ErrorState message={error} /></div>}
      <div className="mt-4 grid grid-cols-2 gap-x-3 gap-y-5 px-5">
        {data?.map((l) => <LookTile key={l.id} look={l} />)}
        {!data && !error && [0, 1, 2, 3].map((i) => <Skel key={i} className="aspect-[4/5] w-full" />)}
      </div>
      {cursor && (
        <div className="px-5 pt-5">
          <button
            onClick={async () => {
              const p = await kb.looks({ limit: 24, cursor });
              setData((d) => [...(d ?? []), ...p.data]);
              setCursor(p.next_cursor);
            }}
            className="h-10 w-full rounded-[2px] border border-ink text-[13px] font-semibold"
          >
            加载更多
          </button>
        </div>
      )}
    </div>
  );
}
