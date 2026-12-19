import { useState } from "react";
import { Icon } from "@/components/ui/Icon";
import type { ScanResults, ScanSearch } from "@/lib/kb-types";

import { Marketplace } from "./Marketplace";
import { WebSources } from "./WebSources";

function SearchLinks({ query }: { query: string }) {
  const [copy, setCopy] = useState("复制");
  const q = encodeURIComponent(query);
  return (
    <div className="mt-2 grid grid-cols-3 items-center border-b border-hair text-center text-[13px] text-ink">
      <a className="py-3 hover:bg-paper-2" href={`https://s.taobao.com/search?q=${q}`} target="_blank" rel="noreferrer">淘宝搜 ↗</a>
      <a className="py-3 hover:bg-paper-2" href={`https://search.jd.com/Search?keyword=${q}&enc=utf-8`} target="_blank" rel="noreferrer">京东搜 ↗</a>
      <button className="flex min-h-11 items-center justify-center gap-1 hover:bg-paper-2" onClick={async () => {
        try { await navigator.clipboard.writeText(query); setCopy("已复制"); }
        catch { setCopy("长按搜词复制"); }
      }}>
        {copy === "已复制" ? <Icon name="check" size={15} /> :
          copy === "复制" && <svg aria-hidden="true" width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.2">
            <path d="M4 11H2V2h9v2" /><rect x="5.5" y="5.5" width="8.5" height="8.5" rx=".5" />
          </svg>}
        <span aria-live="polite">{copy}</span>
      </button>
    </div>
  );
}

export function Results({ data, body, imageId, web, taobao }: {
  data: ScanResults; body: ScanSearch; imageId: string; web: boolean; taobao: boolean;
}) {
  const budget = body.budget_cny;
  const query = data.queries[0].text;
  return (
    <>
      <p className="select-all mt-2 mb-3 break-words text-sm text-graphite">{query}</p>
      {budget && <p className="mt-2 text-xs leading-5 text-graphite">预算仅用于淘宝联盟。外链只带搜词，请在平台内另设 ¥{budget} 上限。</p>}
      {web && !budget && <WebSources imageId={imageId} body={body} />}
      {taobao && <Marketplace imageId={imageId} body={body} />}
      <p className="mt-4 text-xs text-graphite">带上搜词，直接去平台查看</p>
      <SearchLinks query={query} />
      {data.queries[1] && <details className="mt-1 text-[13px]">
        <summary className="cursor-pointer py-3 text-graphite">{body.use_brand ? "去掉品牌和细节，放宽搜索" : "放宽搜索条件"}</summary>
        <p className="select-all text-sm font-semibold">{data.queries[1].text}</p>
        <SearchLinks query={data.queries[1].text} />
      </details>}
    </>
  );
}
