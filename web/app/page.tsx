"use client";

import { AnimatePresence, motion } from "framer-motion";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { Memory, TodayResponse } from "@/lib/types";
import { SCENE_LABEL, SCOPE_LABEL, cityLabel } from "@/lib/taxonomy";
import { LookCollage } from "@/components/look/LookCollage";
import { SaveBar } from "@/components/look/SaveBar";
import { CheckBadge } from "@/components/ui/Badges";
import { Icon } from "@/components/ui/Icon";
import { Button, ErrorState } from "@/components/ui/Primitives";
import { toast } from "@/components/ui/Toast";

const QUICK = ["今天不想穿黑色", "今天要见客户", "想暖和一点", "想试试复古"];

function dateLine() {
  const d = new Date();
  const wk = "日一二三四五六"[d.getDay()];
  return `${d.getMonth() + 1}月${d.getDate()}日 · 周${wk}`;
}

export default function TodayPage() {
  const { onboarded, styleCard } = useStore();
  const [seed, setSeed] = useState(0);
  const [data, setData] = useState<TodayResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [memText, setMemText] = useState("");
  const [memBusy, setMemBusy] = useState(false);
  const [lastMemory, setLastMemory] = useState<Memory | null>(null);

  const load = useCallback((s: number) => {
    setLoading(true);
    setError(null);
    api
      .today(s)
      .then(setData)
      .catch((e) => setError((e as Error).message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => load(seed), [load, seed]);

  async function addMemory(text: string) {
    const t = text.trim();
    if (!t || memBusy) return;
    setMemBusy(true);
    try {
      const m = await api.addMemory(t);
      setLastMemory(m);
      setMemText("");
      toast(`记住了 · ${SCOPE_LABEL[m.scope].label}`);
      load(seed);
    } catch (e) {
      toast((e as Error).message, "lacquer");
    } finally {
      setMemBusy(false);
    }
  }

  return (
    <div className="pb-6">
      <header className="px-5 pt-[max(18px,env(safe-area-inset-top))]">
        <div className="flex items-center justify-between">
          <span className="display text-[26px] italic leading-none">WeMuse</span>
          <span className="eyebrow">{dateLine()}</span>
        </div>
        <div className="mt-8 flex items-end justify-between gap-4">
          <h1 className="cn-title text-[34px] leading-[1.1]">
            今天
            <br />
            穿什么
          </h1>
          <div className="pb-1 text-right">
            <p className="display text-[44px] leading-none tnum">{data ? `${data.weather.temp_c}°` : "—"}</p>
            <p className="mt-1 text-[12px] text-graphite">{data ? `${cityLabel(data.weather.city)} · ${data.weather.label}` : "读取天气"}</p>
          </div>
        </div>
      </header>

      {!onboarded && (
        <Link href="/onboarding?next=/" className="mx-5 mt-6 flex items-center justify-between rounded-2xl bg-ink px-4 py-3.5 text-paper">
          <span>
            <span className="block text-[14px] font-medium">先花 30 秒，告诉我们你的风格占比</span>
            <span className="mt-0.5 block text-[12px] text-paper/65">不做问卷，只拖滑杆</span>
          </span>
          <Icon name="arrow-right" size={18} />
        </Link>
      )}

      <section className="mt-6 px-5">
        <div className="overflow-hidden rounded-[24px] border border-hair bg-card">
          <div className="flex items-center justify-between px-4 pt-4">
            <p className="eyebrow min-w-0 flex-1 truncate pr-2">
              今日推荐 {data?.scene_hint ? `· ${SCENE_LABEL[data.scene_hint]}` : ""} {styleCard ? `· 按「${styleCard.name}」` : ""}
            </p>
            {data && <CheckBadge status={data.look.check.status} compact />}
          </div>
          {error ? (
            <div className="py-6">
              <ErrorState message={error} onRetry={() => load(seed)} />
            </div>
          ) : !data ? (
            <div className="p-4">
              <div className="skeleton aspect-[4/5] w-full rounded-2xl" />
            </div>
          ) : (
            <AnimatePresence mode="wait">
              <motion.div key={data.look.id} initial={{ opacity: 0 }} animate={{ opacity: loading ? 0.5 : 1 }} exit={{ opacity: 0 }}>
                <LookCollage look={data.look} animateIn numbered className="mx-auto w-[90%]" />
                <div className="px-4 pb-4">
                  <h2 className="cn-title text-[21px] leading-snug">{data.look.title}</h2>
                  <p className="mt-1.5 font-mono text-[11.5px] leading-relaxed text-graphite">{data.look.formula}</p>
                  <ol className="mt-4 space-y-2.5 border-t border-hair pt-4">
                    {data.reasons.map((r, i) => (
                      <li key={i} className="grid grid-cols-[22px_1fr] text-[13px] leading-relaxed">
                        <span className="font-mono text-[10.5px] leading-[1.9] text-mute">{String(i + 1).padStart(2, "0")}</span>
                        <span>{r}</span>
                      </li>
                    ))}
                  </ol>
                  {data.memories_applied.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {data.memories_applied.map((m) => (
                        <span key={m.id} className="rounded-full bg-paper-2 px-2.5 py-0.5 text-[11.5px] text-graphite">
                          已遵守：{m.text}
                        </span>
                      ))}
                    </div>
                  )}
                  <div className="mt-4">
                    <SaveBar lookId={data.look.id} compact />
                  </div>
                  <div className="mt-2 grid grid-cols-2 gap-2">
                    <Button variant="line" icon="refresh" onClick={() => setSeed((s) => s + 1)} disabled={loading}>
                      换一套
                    </Button>
                    <Button href={`/looks/${data.look.id}`} iconRight="arrow-right">
                      去调整
                    </Button>
                  </div>
                </div>
              </motion.div>
            </AnimatePresence>
          )}
        </div>
      </section>

      <section className="mt-6 px-5">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addMemory(memText);
          }}
          className="rounded-2xl border border-hair bg-card p-4"
        >
          <label htmlFor="today-memory" className="eyebrow">
            今天有什么讲究
          </label>
          <div className="mt-2.5 flex gap-2">
            <input
              id="today-memory"
              value={memText}
              onChange={(e) => setMemText(e.target.value)}
              placeholder="例如：今天不想穿黑色"
              className="h-11 min-w-0 flex-1 rounded-full border border-hair-2 bg-paper px-4 text-[14px] outline-none placeholder:text-mute focus:border-ink"
            />
            <button type="submit" disabled={!memText.trim() || memBusy} aria-label="记住" className="grid h-11 w-11 place-items-center rounded-full bg-ink text-paper disabled:bg-ink/25">
              <Icon name="arrow-up" size={18} />
            </button>
          </div>
          <div className="no-scrollbar -mx-4 mt-2.5 flex gap-1.5 overflow-x-auto px-4">
            {QUICK.map((q) => (
              <button key={q} type="button" onClick={() => addMemory(q)} disabled={memBusy} className="hit relative h-8 shrink-0 rounded-full border border-hair-2 px-3 text-[12px] text-ink-2 hover:border-ink">
                {q}
              </button>
            ))}
          </div>
          {lastMemory && (
            <p className="mt-3 text-[12px] leading-relaxed text-graphite">
              「{lastMemory.text}」记为<span className="text-ink">{SCOPE_LABEL[lastMemory.scope].label}</span>（{SCOPE_LABEL[lastMemory.scope].hint}）。
              <Link href="/me#memory" className="ml-1 underline underline-offset-2">
                不对？去纠正
              </Link>
            </p>
          )}
        </form>
      </section>

      <section className="mt-8 px-5">
        <p className="eyebrow mb-3">另外两种开始方式</p>
        <ul className="divide-y divide-hair border-y border-hair">
          {[
            { href: "/create", no: "01", t: "为我复刻", en: "Recreate", d: "一张参考图或一个场合，三套方案" },
            { href: "/muse", no: "02", t: "风格名片", en: "Muse Card", d: "滑 10 张，认识自己的风格" },
            { href: "/explore", no: "03", t: "学秀场", en: "Explore", d: "编辑周选、热榜与拆解" },
          ].map((e) => (
            <li key={e.href}>
              <Link href={e.href} className="group flex items-center gap-4 py-4">
                <span className="font-mono text-[11px] text-mute">{e.no}</span>
                <span className="flex-1">
                  <span className="flex items-baseline gap-2">
                    <span className="cn-title text-[18px]">{e.t}</span>
                    <span className="display text-[17px] italic text-graphite">{e.en}</span>
                  </span>
                  <span className="mt-0.5 block text-[12.5px] text-graphite">{e.d}</span>
                </span>
                <Icon name="arrow-right" size={18} className="transition-transform group-hover:translate-x-1" />
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
