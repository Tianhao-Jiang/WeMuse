"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { lessons } from "@/lib/practice";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { GenerateRequest, Look, Scene } from "@/lib/types";
import { CHECK, SCENE_LABEL } from "@/lib/taxonomy";
import { CreateForm, type CreateInput } from "@/components/create/CreateForm";
import { ResultsCarousel, RunProgress, type RunPhase } from "@/components/create/RunView";
import { Button, ErrorState, PageHeader } from "@/components/ui/Primitives";
import { toast } from "@/components/ui/Toast";

type Run = {
  request: GenerateRequest;
  label: string;
  phase: RunPhase;
  palette: string[];
  formulas: { tier: string; formula: string }[];
  looks: Look[];
  elapsed: number | null;
  error?: string;
  live: boolean;
};

function labelFor(req: GenerateRequest) {
  if (req.source.type === "scene" && req.source.scene) return `${SCENE_LABEL[req.source.scene]}场景`;
  if (req.source.type === "muse") return "我的风格名片";
  if (req.source.parsed) return "你上传的参考图";
  return "参考图";
}

function CreatePage() {
  const router = useRouter();
  const params = useSearchParams();
  const { styleMix, weather, styleCard, lastRun, setLastRun, replaceLookInRun, onboarded } = useStore();
  const [run, setRun] = useState<Run | null>(() =>
    params.get("view") === "results" && lastRun
      ? {
          request: lastRun.request,
          label: labelFor(lastRun.request),
          phase: "done",
          palette: [],
          formulas: lastRun.formulas.map((f, i) => ({ tier: lastRun.looks[i]?.tier ?? "safe", formula: f })),
          looks: lastRun.looks,
          elapsed: null,
          live: false,
        }
      : null,
  );
  const [applyingId, setApplyingId] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const autoStarted = useRef(false);

  const start = useCallback(
    async (request: GenerateRequest, label: string) => {
      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      const palette = request.source.parsed?.palette ?? [];
      setRun({ request, label, phase: "parsing", palette, formulas: [], looks: [], elapsed: null, live: true });
      router.replace("/create?view=results", { scroll: false });
      window.scrollTo({ top: 0, behavior: "smooth" });
      const formulas: string[] = [];
      const looks: Look[] = [];
      try {
        await api.generateStream(
          request,
          {
            onParsed: (d) => {
              const p = (d as { palette?: string[] })?.palette;
              setRun((r) => (r ? { ...r, phase: "formulas", palette: p?.length ? p : r.palette } : r));
            },
            onFormula: (f) => {
              formulas.push(f.formula);
              setRun((r) => (r ? { ...r, phase: "formulas", formulas: [...r.formulas, f] } : r));
            },
            onLook: (l) => {
              looks.push(l);
              setRun((r) => (r ? { ...r, phase: "looks", looks: [...r.looks, l] } : r));
            },
            onDone: (d) => {
              setRun((r) => (r ? { ...r, phase: "done", elapsed: d.elapsed_ms } : r));
            },
          },
          ctrl.signal,
        );
        setRun((r) => (r && r.phase !== "done" ? { ...r, phase: "done" } : r));
        if (looks.length) setLastRun({ request, looks, formulas, at: Date.now() });
      } catch (e) {
        if ((e as Error).name === "AbortError") return;
        setRun((r) => (r ? { ...r, phase: "error", error: (e as Error).message } : r));
      }
    },
    [router, setLastRun],
  );

  const baseRequest = useCallback(
    (source: GenerateRequest["source"], seed = 0): GenerateRequest => ({
      source,
      style_mix: styleMix,
      weather,
      locked_item_ids: [],
      reject_item_ids: [],
      seed,
    }),
    [styleMix, weather],
  );

  // Both direct entries come from explicit actions. Ignore unknown references.
  const source = params.get("source");
  const lesson = lessons.find(l => l.id === params.get("lesson"));
  const example = lesson?.examples.find(e => "ref_" + e.photo === params.get("ref"));
  useEffect(() => {
    if (autoStarted.current || (source !== "muse" && !(source === "practice" && example))) return;
    // Let the first Strict Mode cleanup cancel its scheduled run before opening a stream.
    const timer = window.setTimeout(() => {
      autoStarted.current = true;
      if (source === "practice" && example) {
        // These are styling studies. The default city forecast could exclude the example itself.
        start({
          ...baseRequest({ type: "reference", reference_id: "ref_" + example.photo }),
          locked_item_ids: example.anchors,
          weather: undefined,
        }, "穿搭练习 · " + example.label);
      } else {
        const req = { ...baseRequest({ type: "muse" }), style_mix: styleCard?.mix ?? styleMix };
        start(req, "我的风格名片");
      }
    }, 0);
    return () => window.clearTimeout(timer);
  }, [source, example, baseRequest, start, styleCard, styleMix]);

  useEffect(() => () => abortRef.current?.abort(), []);

  function onSubmit(input: CreateInput) {
    if (input.kind === "scene") start(baseRequest({ type: "scene", scene: input.scene }), `${input.label}场景`);
    else start(baseRequest({ type: "reference", reference_id: input.reference_id, parsed: input.parsed }), input.label);
  }

  async function applySuggestion(look: Look) {
    setApplyingId(look.id);
    try {
      const next = await api.swap(look.id, look.swap_suggestion.slot, look.swap_suggestion.to.id);
      setRun((r) => (r ? { ...r, looks: r.looks.map((l) => (l.id === look.id ? next : l)) } : r));
      replaceLookInRun(look.id, next);
      toast(`已换上 ${look.swap_suggestion.to.name} · 整套${CHECK[next.check.status].short}`);
    } catch (e) {
      toast((e as Error).message, "lacquer");
    } finally {
      setApplyingId(null);
    }
  }

  if (!run && source === "practice" && example) {
    return <p className="px-5 py-12 text-sm" role="status">正在准备参考穿法…</p>;
  }

  if (!run) {
    const sceneFirst = params.get("source") === "scene" || params.has("scene");
    return (
      <>
        <PageHeader overline={sceneFirst ? "搭配指南" : "No.01 — 为我复刻"} title={sceneFirst ? "今天去哪儿？" : "为我复刻"} en={sceneFirst ? "Occasion" : "Recreate"}>
          <p className="mt-3 text-[14px] leading-relaxed text-graphite">
            {sceneFirst ? "选个场合，看看三套不同的穿法。可以换掉其中一件，比较整套的变化。" : "给一张图或一个场合，拿到稳妥、个性、突破三套搭配。每一套都说明为什么成立，哪一件可以换。"}
          </p>
          {!onboarded && !sceneFirst && (
            <a href="/onboarding?next=/create" className="mt-4 flex items-center justify-between rounded-2xl bg-ink px-4 py-3 text-paper">
              <span className="text-[13px]">先用 30 秒设定风格占比，结果会更像你</span>
              <span className="font-mono text-[11px] opacity-70">GO →</span>
            </a>
          )}
          {lastRun && (
            <button
              onClick={() =>
                setRun({
                  request: lastRun.request,
                  label: labelFor(lastRun.request),
                  phase: "done",
                  palette: [],
                  formulas: lastRun.formulas.map((f, i) => ({ tier: lastRun.looks[i]?.tier ?? "safe", formula: f })),
                  looks: lastRun.looks,
                  elapsed: null,
                  live: false,
                })
              }
              className="mt-4 flex w-full items-center justify-between rounded-2xl border border-hair bg-card px-4 py-3 text-left"
            >
              <span>
                <span className="eyebrow block">上一次</span>
                <span className="mt-0.5 block text-[13px]">{labelFor(lastRun.request)} · 三套方案</span>
              </span>
              <span className="text-[12px] text-graphite">继续看 →</span>
            </button>
          )}
        </PageHeader>
        <CreateForm sceneFirst={sceneFirst} initialRef={params.get("ref")} initialScene={params.get("scene") as Scene | null} onSubmit={onSubmit} busy={false} />
      </>
    );
  }

  const seed = run.request.seed ?? 0;
  const isPractice = run.request.source.type === "reference" &&
    !run.request.weather && !!run.request.locked_item_ids?.length;
  return (
    <div className="pb-6">
      <PageHeader
        overline={isPractice ? "穿搭练习 · 不计天气" : run.request.source.type === "scene" ? "按场合搭 · 结果" : "参考搭配 · 结果"}
        title={run.phase === "done" ? "三套，各有分寸" : "正在搭"}
        right={
          <button
            onClick={() => {
              abortRef.current?.abort();
              setRun(null);
              router.replace(run.request.source.type === "scene" ? "/create?source=scene" : "/create", { scroll: false });
            }}
            className="text-[13px] text-graphite underline-offset-4 hover:underline"
          >
            重新开始
          </button>
        }
      />
      <div className="px-5">
        <RunProgress
          phase={run.phase}
          sourceLabel={run.label}
          palette={run.palette}
          formulas={run.formulas}
          lookCount={run.looks.length}
          elapsed={run.elapsed}
        />
      </div>
      {run.phase === "error" ? (
        <div className="mt-6">
          <ErrorState message={run.error ?? "生成失败"} onRetry={() => start(run.request, run.label)} />
        </div>
      ) : (
        <div className="mt-6">
          <ResultsCarousel looks={run.looks} animateIn={run.live} onApplySuggestion={applySuggestion} applyingId={applyingId} />
        </div>
      )}
      {run.phase === "done" && (
        <div className="mt-6 flex gap-2 px-5">
          <Button variant="line" className="flex-1" icon="refresh" onClick={() => start({ ...run.request, seed: seed + 1 }, run.label)}>
            换一批
          </Button>
          <Button variant="ghost" className="flex-1" onClick={() => router.push("/muse")}>
            去做风格名片
          </Button>
        </div>
      )}
    </div>
  );
}

export default function Page() {
  return (
    <Suspense>
      <CreatePage />
    </Suspense>
  );
}
