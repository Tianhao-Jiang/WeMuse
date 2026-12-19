"use client";

import { AnimatePresence, motion } from "framer-motion";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, getSessionId } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { Look, Memory, MemoryScope, Progress, SavedState } from "@/lib/types";
import { SCOPE_LABEL, STYLE_BY_KEY, sortedMix } from "@/lib/taxonomy";
import { LookCollage } from "@/components/look/LookCollage";
import { PracticeNotes } from "@/components/v2/Practice";
import { Icon } from "@/components/ui/Icon";
import { PageHeader, SectionTitle } from "@/components/ui/Primitives";
import { toast } from "@/components/ui/Toast";

const SAVED_TABS: { key: SavedState; label: string }[] = [
  { key: "favorite", label: "收藏" },
  { key: "plan", label: "计划穿" },
  { key: "worn", label: "穿过" },
];

function MemoryRow({ m, onChange, onDelete }: { m: Memory; onChange: (p: Partial<Memory>) => void; onDelete: () => void }) {
  return (
    <motion.li layout initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0, height: 0 }} className={`py-3.5 ${m.active ? "" : "opacity-45"}`}>
      <div className="flex items-start justify-between gap-3">
        <p className="text-[14px] leading-snug">「{m.text}」</p>
        <div className="flex shrink-0 items-center gap-1">
          <button
            onClick={() => onChange({ active: !m.active })}
            role="switch"
            aria-checked={m.active}
            aria-label={m.active ? "停用这条记忆" : "启用这条记忆"}
            className={`hit relative h-6 w-10 rounded-full transition-colors ${m.active ? "bg-ink" : "bg-ink/15"}`}
          >
            <motion.span layout className="absolute top-1 h-4 w-4 rounded-full bg-paper" style={{ left: m.active ? 20 : 4 }} />
          </button>
          <button onClick={onDelete} aria-label="删除这条记忆" className="grid h-10 w-10 place-items-center rounded-full text-graphite hover:bg-ink/5">
            <Icon name="trash" size={16} />
          </button>
        </div>
      </div>
      <div className="mt-2 flex items-center gap-1.5">
        {(Object.keys(SCOPE_LABEL) as MemoryScope[]).map((s) => (
          <button
            key={s}
            onClick={() => s !== m.scope && onChange({ scope: s })}
            aria-pressed={m.scope === s}
            className={`hit relative h-8 rounded-full px-3 text-[12px] transition-colors ${m.scope === s ? "bg-ink text-paper" : "border border-hair-2 text-graphite hover:border-ink/50"}`}
          >
            {SCOPE_LABEL[s].label}
          </button>
        ))}
        <span className="ml-auto font-mono text-[10px] text-mute">
          {m.scope === "today" && m.expires_at ? `至 ${new Date(m.expires_at).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}` : SCOPE_LABEL[m.scope].hint}
        </span>
      </div>
    </motion.li>
  );
}

function Meter({ label, value, max, done }: { label: string; value: number; max: number; done?: boolean }) {
  const pct = Math.min(1, value / max);
  const ok = done ?? value >= max;
  return (
    <li className="grid grid-cols-[96px_1fr_54px] items-center gap-3 py-2.5">
      <span className="text-[13px]">{label}</span>
      <span className="h-[3px] overflow-hidden rounded-full bg-ink/10">
        <motion.span initial={{ width: 0 }} animate={{ width: `${pct * 100}%` }} transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }} className={`block h-full rounded-full ${ok ? "bg-ink" : "bg-ochre"}`} />
      </span>
      <span className="text-right font-mono text-[11.5px] tnum">
        {ok ? <span className="inline-flex items-center gap-0.5"><Icon name="check" size={12} strokeWidth={2} />达成</span> : `${value}/${max}`}
      </span>
    </li>
  );
}

export default function MePage() {
  const styleCard = useStore((s) => s.styleCard);
  const styleMix = useStore((s) => s.styleMix);
  const [memories, setMemories] = useState<Memory[] | null>(null);
  const [memText, setMemText] = useState("");
  const [savedTab, setSavedTab] = useState<SavedState>("favorite");
  const [looks, setLooks] = useState<Look[] | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [offline, setOffline] = useState<string | null>(null);

  const loadMem = useCallback(() => api.memories().then(setMemories).catch((e) => setOffline((e as Error).message)), []);
  useEffect(() => {
    loadMem();
    api.progress().then(setProgress).catch(() => {});
  }, [loadMem]);
  useEffect(() => {
    setLooks(null);
    api.myLooks(savedTab).then(setLooks).catch(() => setLooks([]));
  }, [savedTab]);

  async function add(e: React.FormEvent) {
    e.preventDefault();
    const t = memText.trim();
    if (!t) return;
    try {
      const m = await api.addMemory(t);
      setMemories((ms) => [m, ...(ms ?? [])]);
      setMemText("");
      toast(`记为「${SCOPE_LABEL[m.scope].label}」，不对可以直接改`);
    } catch (err) {
      toast((err as Error).message, "lacquer");
    }
  }

  async function patch(m: Memory, p: Partial<Memory>) {
    setMemories((ms) => ms?.map((x) => (x.id === m.id ? { ...x, ...p } : x)) ?? null);
    try {
      const next = await api.patchMemory(m.id, { scope: p.scope, active: p.active });
      setMemories((ms) => ms?.map((x) => (x.id === m.id ? next : x)) ?? null);
    } catch (err) {
      toast((err as Error).message, "lacquer");
      loadMem();
    }
  }

  async function remove(m: Memory) {
    setMemories((ms) => ms?.filter((x) => x.id !== m.id) ?? null);
    try {
      await api.deleteMemory(m.id);
    } catch {
      loadMem();
    }
  }

  const mix = sortedMix(styleCard?.mix ?? styleMix);
  const sid = getSessionId().slice(0, 4).toUpperCase();
  const t = progress?.thresholds ?? {};

  return (
    <div className="pb-10">
      <PageHeader overline={`访客 · ${sid} · 免登录`} title="我的" en="ME">
        <p className="mt-3 text-[13px] leading-relaxed text-graphite">
          管理你的练习笔记、收藏和搭配偏好。当前使用访客身份，建议在同一浏览器回看。
        </p>
      </PageHeader>

      <Link href="/muse" className="mx-5 flex items-center gap-4 rounded-[2px] bg-ink px-4 py-4 text-paper">
        <div className="flex h-14 w-10 shrink-0 flex-col overflow-hidden rounded-md">
          {(styleCard?.palette ?? mix.map(([k]) => STYLE_BY_KEY[k]?.swatch[0])).slice(0, 4).map((c, i) => (
            <span key={i} className="flex-1" style={{ background: c }} />
          ))}
        </div>
        <div className="min-w-0 flex-1">
          <p className="font-mono text-[9.5px] uppercase tracking-[0.16em] text-paper/55">Style Card</p>
          <p className="cn-title mt-1 truncate text-[18px]">{styleCard?.name ?? "还没有名片"}</p>
          <p className="mt-0.5 truncate text-[12px] text-paper/65">
            {mix.slice(0, 3).map(([k, v]) => `${STYLE_BY_KEY[k]?.label} ${Math.round(v * 100)}%`).join(" · ")}
          </p>
        </div>
        <Icon name="chevron-right" size={18} />
      </Link>

      <PracticeNotes />

      <section className="mt-6 px-5">
        <p className="meta text-mute">TOOLS · 基础工具</p>
        <div className="mt-2 grid grid-cols-2 gap-2">
          {[
            { href: "/create?source=scene", label: "按场合搭一套", sub: "稳妥 / 个性 / 突破三套" },
            { href: "/today", label: "今天穿什么", sub: "按天气和记忆" },
            { href: "/explore", label: "编辑拆解", sub: "公式与公约" },
            { href: "/muse", label: "风格名片", sub: "滑卡选偏好" },
          ].map((t) => (
            <Link key={t.href} href={t.href} className="rounded-[2px] border border-hair bg-card px-3 py-3 hover:border-ink">
              <span className="block text-[13.5px] font-semibold">{t.label} →</span>
              <span className="mt-0.5 block text-[11.5px] text-mute">{t.sub}</span>
            </Link>
          ))}
        </div>
      </section>

      <section id="memory" className="mt-9 scroll-mt-4">
        <SectionTitle index="01" title="偏好记忆" action={<span className="text-[12px] text-graphite">收藏只算兴趣，不算偏好</span>} />
        <div className="px-5">
          <form onSubmit={add} className="flex gap-2">
            <input
              value={memText}
              onChange={(e) => setMemText(e.target.value)}
              placeholder="一直不穿紧身裤 / 想试复古"
              aria-label="添加偏好记忆"
              className="h-11 min-w-0 flex-1 rounded-full border border-hair-2 bg-card px-4 text-[14px] outline-none placeholder:text-mute focus:border-ink"
            />
            <button type="submit" disabled={!memText.trim()} aria-label="添加" className="grid h-11 w-11 place-items-center rounded-full bg-ink text-paper disabled:bg-ink/25">
              <Icon name="plus" size={18} />
            </button>
          </form>
          <p className="mt-2 text-[11.5px] leading-relaxed text-mute">「今天」只影响今天；「一直 / 从不」作为长期约束；「想试」提高探索权重。判断错了直接点下面的按钮改。</p>
          {offline && !memories ? (
            <p className="py-6 text-center text-[13px] text-graphite">{offline}</p>
          ) : (
            <ul className="mt-2 divide-y divide-hair border-b border-hair">
              <AnimatePresence initial={false}>
                {memories?.map((m) => <MemoryRow key={m.id} m={m} onChange={(p) => patch(m, p)} onDelete={() => remove(m)} />)}
              </AnimatePresence>
              {memories?.length === 0 && <li className="py-6 text-center text-[13px] text-mute">还没有记忆。试试「今天不想穿黑色」。</li>}
            </ul>
          )}
        </div>
      </section>

      <section className="mt-9">
        <SectionTitle index="02" title="已保存" />
        <div className="flex gap-1.5 px-5">
          {SAVED_TABS.map((s) => (
            <button key={s.key} onClick={() => setSavedTab(s.key)} aria-pressed={savedTab === s.key} className={`hit relative h-9 rounded-full px-3.5 text-[12.5px] transition-colors ${savedTab === s.key ? "bg-ink text-paper" : "border border-hair-2 text-graphite"}`}>
              {s.label}
            </button>
          ))}
        </div>
        <div className="mt-3 px-5">
          {looks === null ? (
            <div className="grid grid-cols-3 gap-2">{Array.from({ length: 3 }).map((_, i) => <div key={i} className="skeleton aspect-[4/5] rounded-xl" />)}</div>
          ) : looks.length === 0 ? (
            <p className="rounded-2xl border border-dashed border-hair-2 py-8 text-center text-[13px] text-graphite">
              这里还空着。<Link href="/create" className="underline underline-offset-2">去复刻一套</Link>
            </p>
          ) : (
            <div className="grid grid-cols-3 gap-2">
              {looks.map((l) => (
                <Link key={l.id} href={`/looks/${l.id}`} className="overflow-hidden rounded-xl border border-hair bg-card">
                  <LookCollage look={l} showPalette={false} showLock={false} />
                  <p className="truncate border-t border-hair px-2 py-1.5 text-[11px]">{l.title}</p>
                </Link>
              ))}
            </div>
          )}
        </div>
      </section>

      <section className="mt-9">
        <SectionTitle index="03" title="社区资格" action={<span className={`text-[12px] ${progress?.unlocked ? "text-ink" : "text-ochre"}`}>{progress ? (progress.unlocked ? "已解锁" : "未解锁") : ""}</span>} />
        <div className="px-5">
          <p className="text-[12.5px] leading-relaxed text-graphite">
            完整社区的浏览、发帖、互评与投票需要解锁。门槛是试验值，用来让讨论有质量，不是为了卡人。
          </p>
          {progress ? (
            <>
              <ul className="mt-3 border-y border-hair">
                <Meter label="账号天数" value={progress.account_age_days} max={t.account_age_days ?? 14} />
                <Meter label="有效活跃日" value={progress.active_days_28} max={t.active_days_28 ?? 8} />
                <Meter label="跨自然周" value={progress.weeks_spanned} max={t.weeks_spanned ?? 2} />
                <Meter label="私人任务" value={progress.private_tasks} max={t.private_tasks ?? 3} />
                <Meter label="结构化试评" value={progress.structured_critiques} max={t.structured_critiques ?? 1} />
                <Meter label="安全状态" value={progress.safety_clear ? 1 : 0} max={1} done={progress.safety_clear} />
              </ul>
              <p className="mt-2 text-[11.5px] text-mute">结构化试评的入口将在 S1 随公开精选一起开放。</p>
              {progress.next_steps.length > 0 && (
                <div className="mt-4 rounded-2xl bg-paper-2/70 px-4 py-3.5">
                  <p className="eyebrow mb-2">接下来</p>
                  <ul className="space-y-1.5 text-[13px] leading-relaxed">
                    {progress.next_steps.map((s, i) => (
                      <li key={i} className="flex gap-2">
                        <span className="text-mute">—</span>
                        {s}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          ) : (
            <div className="skeleton mt-3 h-48 rounded-2xl" />
          )}
        </div>
      </section>

      <section className="mx-5 mt-9 rounded-2xl border border-dashed border-hair-2 px-4 py-4">
        <div className="flex items-center justify-between">
          <p className="cn-title text-[16px]">私人衣橱</p>
          <span className="rounded-full bg-paper-2 px-2 py-0.5 font-mono text-[10px] text-graphite">S2</span>
        </div>
        <p className="mt-1.5 text-[12.5px] leading-relaxed text-graphite">
          从自己的穿搭照片里识别单品、提示重复、确认后入库。首版先不做全量上传，等「今天穿什么」被验证再开放。
        </p>
      </section>
    </div>
  );
}
