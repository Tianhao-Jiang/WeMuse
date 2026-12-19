"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { kb } from "@/lib/kb-api";
import type { AskResponse } from "@/lib/kb-types";
import { AskBox } from "@/components/v2/AskBox";
import { AnswerView } from "@/components/v2/blocks/Answer";
import { TopBar } from "@/components/v2/Bits";
import { ImageParser } from "@/components/v2/ImageParser";
import { ErrorState } from "@/components/ui/Primitives";

type Turn = { id: string; query: string; res?: AskResponse; error?: string; imageId?: string | null };

const STORE = "wemuse.ask.v2";
const LOADING = ["正在对齐人物和场次…", "正在核对场次记录与品牌档案…", "按证据等级排好来源…", "匹配同风格的平替…"];

function Loading() {
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setI((x) => Math.min(x + 1, LOADING.length - 1)), 650);
    return () => clearInterval(t);
  }, []);
  return (
    <div className="space-y-3 px-5 py-2" aria-busy="true">
      <p className="meta text-accent">{LOADING[i]}</p>
      <div className="skeleton h-28 w-full rounded-[2px]" />
      <div className="skeleton h-4 w-3/4 rounded-[2px]" />
      <div className="skeleton h-4 w-1/2 rounded-[2px]" />
    </div>
  );
}

function AskInner() {
  const params = useSearchParams();
  const router = useRouter();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [imageMode, setImageMode] = useState(params.get("mode") === "image");
  const started = useRef(false);
  const bottom = useRef<HTMLDivElement>(null);

  // Restore the thread when coming back from a brand or outfit page.
  useEffect(() => {
    try {
      const raw = sessionStorage.getItem(STORE);
      if (raw) {
        const s = JSON.parse(raw) as { threadId: string | null; turns: Turn[] };
        setTurns(s.turns.filter((t) => t.res));
        setThreadId(s.threadId);
      }
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    try {
      sessionStorage.setItem(STORE, JSON.stringify({ threadId, turns: turns.filter((t) => t.res).slice(-8) }));
    } catch {
      /* quota */
    }
  }, [turns, threadId]);

  const ask = useCallback(
    async (query: string, imageId: string | null = null) => {
      const id = crypto.randomUUID();
      setTurns((ts) => [...ts, { id, query, imageId }]);
      setBusy(true);
      setTimeout(() => document.getElementById(`turn-${id}`)?.scrollIntoView({ behavior: "smooth", block: "start" }), 30);
      try {
        const res = await kb.ask({ query, thread_id: threadId, image_id: imageId, client_turn_id: id });
        setThreadId(res.thread_id);
        setTurns((ts) => ts.map((t) => (t.id === id ? { ...t, res } : t)));
      } catch (e) {
        const err = e as Error & { status?: number };
        // A thread that expired server-side: start over without it.
        if (err.status === 404 && threadId) setThreadId(null);
        setTurns((ts) => ts.map((t) => (t.id === id ? { ...t, error: err.message } : t)));
      } finally {
        setBusy(false);
      }
    },
    [threadId],
  );

  useEffect(() => {
    const q = params.get("q");
    if (q && !started.current) {
      started.current = true;
      // A fresh question from the home page starts a new thread.
      setThreadId(null);
      setTurns([]);
      router.replace("/ask");
      void (async () => {
        setTurns([]);
        const id = crypto.randomUUID();
        setTurns([{ id, query: q }]);
        setBusy(true);
        try {
          const res = await kb.ask({ query: q, client_turn_id: id });
          setThreadId(res.thread_id);
          setTurns([{ id, query: q, res }]);
        } catch (e) {
          setTurns([{ id, query: q, error: (e as Error).message }]);
        } finally {
          setBusy(false);
        }
      })();
    }
  }, [params, router]);

  const empty = turns.length === 0 && !imageMode;

  return (
    <div className="min-h-dvh pb-[calc(88px+env(safe-area-inset-bottom))]">
      <TopBar
        back={false}
        title={turns.length ? `${turns.length} 问 · 线程` : "问搭"}
        right={
          turns.length > 0 ? (
            <button
              onClick={() => {
                setTurns([]);
                setThreadId(null);
                sessionStorage.removeItem(STORE);
              }}
              className="hit meta relative px-2 text-mute hover:text-ink"
            >
              新问题
            </button>
          ) : undefined
        }
      />

      {empty && (
        <div className="px-5 pt-10">
          <p className="meta text-mute">ASK · 问搭</p>
          <h1 className="cn-title mt-2 text-[26px] leading-tight">想了解哪种穿法？</h1>
          <p className="mt-3 text-[13.5px] leading-relaxed text-graphite">
            从一套造型、一个品牌或一个场合开始。这里的人物、品牌和场次均为虚构示例。
          </p>
          <div className="mt-6 space-y-2">
            {["林遥在冬日画展穿了什么", "砚灰是什么风格，有什么平替", "巴恩风怎么穿", "通勤穿什么"].map((q) => (
              <button key={q} onClick={() => ask(q)} className="block w-full border-b border-hair py-3 text-left text-[14.5px] font-medium hover:text-accent">
                {q} <span className="text-mute">→</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {imageMode && (
        <div className="border-b border-hair pb-6 pt-4">
          <ImageParser
            onCancel={() => setImageMode(false)}
            onConfirm={(imageId, q) => {
              setImageMode(false);
              void ask(q, imageId);
            }}
          />
        </div>
      )}

      <div className="divide-y divide-hair">
        {turns.map((t) => (
          <article key={t.id} id={`turn-${t.id}`} className="scroll-mt-12 pb-6 pt-5">
            <div className="px-5 pb-5">
              <p className="meta text-mute">Q{t.imageId ? " · 带截图" : ""}</p>
              <h2 className="cn-title mt-1 text-[21px] leading-snug">{t.query}</h2>
              {t.res && (
                <p className="meta mt-1.5 text-mute">
                  {t.res.mode === "llm_assisted" ? "AI 辅助 · 事实来自知识库" : "知识库模式"} · 截至 {t.res.as_of.slice(0, 10).replace(/-/g, ".")}
                </p>
              )}
            </div>
            {t.res ? (
              <AnswerView res={t.res} scope={`t${t.id.slice(0, 6)}`} onAsk={(q) => ask(q)} />
            ) : t.error ? (
              <ErrorState message={t.error} onRetry={() => ask(t.query, t.imageId ?? null)} />
            ) : (
              <Loading />
            )}
          </article>
        ))}
      </div>
      <div ref={bottom} />

      <div className="fixed bottom-0 left-1/2 z-40 w-full max-w-[440px] -translate-x-1/2 border-t border-hair bg-paper/95 px-3 pb-[calc(10px+env(safe-area-inset-bottom))] pt-2.5 backdrop-blur-md">
        <AskBox
          compact
          busy={busy}
          onSubmit={(q) => ask(q)}
          onImage={() => router.push("/scan")}
          placeholder={turns.length ? "接着问：预算 300 以内、换成通勤版…" : "问场次、查牌子，或拍照找款"}
        />
        <div className="mt-1.5 flex justify-between px-1">
          <button onClick={() => router.push("/")} className="hit meta relative text-graphite hover:text-ink">
            ← 发现
          </button>
          <span className="meta text-graphite">没有来源的，标为推荐</span>
        </div>
      </div>
    </div>
  );
}

export default function AskPage() {
  return (
    <Suspense>
      <AskInner />
    </Suspense>
  );
}
