"use client";

import { useEffect, useState } from "react";
import { kb } from "@/lib/kb-api";
import type { TopicCard } from "@/lib/kb-types";
import { TopicTile } from "@/components/v2/blocks/Answer";
import { Skel, TopBar } from "@/components/v2/Bits";
import { ErrorState } from "@/components/ui/Primitives";

export default function TopicsPage() {
  const [data, setData] = useState<TopicCard[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    kb.topics(50).then((p) => setData(p.data)).catch((e) => setError((e as Error).message));
  }, []);
  return (
    <div className="pb-10">
      <TopBar title="TRENDS · 本季话题" />
      <div className="px-5 pt-5">
        <h1 className="cn-title text-[24px]">现在流行什么，怎么穿不土</h1>
        <p className="mt-1 text-[12.5px] text-graphite">数据信号附来源；话题判断与穿法是编辑分析。</p>
      </div>
      {error && <div className="mt-8"><ErrorState message={error} /></div>}
      <div className="mt-4 space-y-3 px-5">
        {data?.map((t) => <TopicTile key={t.id} t={t} />)}
        {!data && !error && [0, 1, 2].map((i) => <Skel key={i} className="h-36 w-full" />)}
      </div>
    </div>
  );
}
