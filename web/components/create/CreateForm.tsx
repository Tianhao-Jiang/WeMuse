"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import { SCENES, WEATHER_PRESETS, describeMix } from "@/lib/taxonomy";
import type { ParsedReference, Reference, Scene, StyleKey } from "@/lib/types";
import { MixLine } from "@/components/look/LookCard";
import { MixSheet } from "@/components/style/MixSheet";
import { Button, Chip } from "@/components/ui/Primitives";
import { EvidenceTag } from "@/components/ui/Badges";
import { Icon } from "@/components/ui/Icon";
import { toast } from "@/components/ui/Toast";
import { extractPalette } from "./palette";

export type CreateInput =
  | { kind: "reference"; reference_id?: string; parsed?: ParsedReference; label: string }
  | { kind: "scene"; scene: Scene; label: string };

const SOURCE_TYPE: Record<Reference["source_type"], string> = {
  runway: "秀场",
  street: "街拍",
  brand: "品牌风格",
  celebrity_style: "舞台风格",
};

function RefImage({ r, className = "" }: { r: Reference; className?: string }) {
  const [broken, setBroken] = useState(false);
  if (broken || !r.image_url) {
    return (
      <div className={`flex flex-col justify-end p-3 ${className}`} style={{ background: r.palette[0] ?? "#ddd" }}>
        <div className="flex gap-1">
          {r.palette.slice(1, 5).map((c) => (
            <span key={c} className="h-6 flex-1 rounded-sm" style={{ background: c }} />
          ))}
        </div>
      </div>
    );
  }
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={r.image_url} alt={r.title} onError={() => setBroken(true)} className={`object-cover ${className}`} />;
}

export function CreateForm({
  initialRef,
  initialScene,
  sceneFirst = false,
  onSubmit,
  busy,
}: {
  initialRef?: string | null;
  initialScene?: Scene | null;
  sceneFirst?: boolean;
  onSubmit: (input: CreateInput) => void;
  busy: boolean;
}) {
  const { styleMix, selectedStyles, setMix, setStyles, weather, setWeather, onboarded } = useStore();
  const [mode, setMode] = useState<"reference" | "scene">(initialScene || sceneFirst ? "scene" : "reference");
  const [refs, setRefs] = useState<Reference[] | null>(null);
  const [refId, setRefId] = useState<string | null>(initialRef ?? null);
  const [scene, setScene] = useState<Scene | null>(initialScene ?? null);
  const [upload, setUpload] = useState<{ url: string; palette: string[]; parsed?: ParsedReference; parsing: boolean } | null>(null);
  const [mixOpen, setMixOpen] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.references().then(setRefs).catch(() => setRefs([]));
  }, []);

  useEffect(() => () => {
    if (upload?.url) URL.revokeObjectURL(upload.url);
  }, [upload?.url]);

  async function onFile(file: File) {
    if (!/^image\/(jpeg|png|webp)$/.test(file.type)) return toast("只支持 JPG / PNG / WebP", "lacquer");
    if (file.size > 8 * 1024 * 1024) return toast("图片请小于 8MB", "lacquer");
    const url = URL.createObjectURL(file);
    setRefId(null);
    setUpload({ url, palette: [], parsing: true });
    const palette = await extractPalette(file).catch(() => []);
    setUpload((u) => (u ? { ...u, palette } : u));
    try {
      const parsed = await api.parseReference({ file });
      setUpload((u) => (u ? { ...u, parsed, palette: parsed.palette?.length ? parsed.palette : u.palette, parsing: false } : u));
    } catch (e) {
      setUpload((u) => (u ? { ...u, parsing: false } : u));
      toast((e as Error).message, "lacquer");
    }
  }

  const selectedRef = refs?.find((r) => r.id === refId) ?? null;
  const ready = mode === "reference" ? Boolean(selectedRef || upload?.parsed) : Boolean(scene);

  function submit() {
    if (mode === "reference") {
      if (upload?.parsed) onSubmit({ kind: "reference", parsed: upload.parsed, label: "你上传的参考图" });
      else if (selectedRef) onSubmit({ kind: "reference", reference_id: selectedRef.id, label: selectedRef.title });
    } else if (scene) {
      onSubmit({ kind: "scene", scene, label: SCENES.find((s) => s.key === scene)?.label ?? scene });
    }
  }

  const keys = (Object.keys(styleMix) as StyleKey[]).filter((k) => (styleMix[k] ?? 0) > 0);

  return (
    <div className="pb-32">
      {/* 01 — source */}
      <section className="px-5">
        <div className="flex items-baseline justify-between">
          <h2 className="flex items-baseline gap-2.5">
            <span className="eyebrow tnum">01</span>
            <span className="cn-title text-[17px]">从哪儿开始</span>
          </h2>
          <div role="tablist" className="flex rounded-full bg-paper-2 p-0.5 text-[12.5px]">
            {(["reference", "scene"] as const).map((m) => (
              <button
                key={m}
                role="tab"
                aria-selected={mode === m}
                onClick={() => setMode(m)}
                className={`hit relative h-8 rounded-full px-3.5 transition-colors ${mode === m ? "text-paper" : "text-graphite"}`}
              >
                {mode === m && (
                  <motion.span layoutId="src-pill" className="absolute inset-0 rounded-full bg-ink" transition={{ type: "spring", stiffness: 500, damping: 40 }} />
                )}
                <span className="relative">{m === "reference" ? "一张参考图" : "一个场景"}</span>
              </button>
            ))}
          </div>
        </div>

        <AnimatePresence mode="wait" initial={false}>
          {mode === "reference" ? (
            <motion.div key="ref" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.22 }}>
              <input
                ref={fileRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) onFile(f);
                  e.target.value = "";
                }}
              />
              {upload ? (
                <div className="mt-4 overflow-hidden rounded-[2px] border border-ink bg-card">
                  <div className="flex gap-3 p-3">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={upload.url} alt="你上传的参考图" className="h-36 w-28 shrink-0 rounded-xl object-cover" />
                    <div className="min-w-0 flex-1 py-1">
                      <p className="eyebrow">你的参考图</p>
                      <div className="mt-2 flex overflow-hidden rounded-md">
                        {(upload.palette.length ? upload.palette : ["#ddd", "#ccc", "#bbb"]).map((c, i) => (
                          <motion.span
                            key={c + i}
                            initial={{ scaleY: 0 }}
                            animate={{ scaleY: 1 }}
                            transition={{ delay: i * 0.06 }}
                            className="h-7 flex-1 origin-bottom"
                            style={{ background: c }}
                          />
                        ))}
                      </div>
                      {upload.parsing ? (
                        <p className="caret mt-3 text-[12.5px] text-graphite">正在读材质与轮廓</p>
                      ) : upload.parsed ? (
                        <ul className="mt-2.5 space-y-1 text-[12px]">
                          {upload.parsed.detected_items.slice(0, 3).map((d, i) => (
                            <li key={i} className="flex items-center justify-between gap-2">
                              <span className="truncate">
                                {d.color.name} · {d.attributes.find((a) => a.attribute === "sheen" || a.attribute === "weave")?.value ?? d.shape}
                              </span>
                              <EvidenceTag evidence="image_inferred" />
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className="mt-3 text-[12px] text-lacquer">没解析成功，换一张试试。</p>
                      )}
                    </div>
                  </div>
                  {upload.parsed?.questions?.[0] && (
                    <p className="border-t border-hair px-3 py-2.5 text-[12.5px] text-graphite">
                      <span className="mr-1.5 font-medium text-ink">想确认一下</span>
                      {upload.parsed.questions[0]}
                    </p>
                  )}
                  <div className="flex border-t border-hair text-[12.5px]">
                    <button className="flex-1 py-2.5 hover:bg-ink/5" onClick={() => fileRef.current?.click()}>
                      换一张
                    </button>
                    <button className="flex-1 border-l border-hair py-2.5 text-graphite hover:bg-ink/5" onClick={() => setUpload(null)}>
                      不用了
                    </button>
                  </div>
                </div>
              ) : (
                <button
                  onClick={() => fileRef.current?.click()}
                  className="group mt-4 flex w-full items-center gap-4 rounded-[2px] border border-dashed border-ink/35 bg-card/60 px-4 py-5 text-left transition-colors hover:border-ink"
                >
                  <span className="grid h-12 w-12 place-items-center rounded-full bg-ink text-paper transition-transform group-active:scale-95">
                    <Icon name="upload" size={20} />
                  </span>
                  <span>
                    <span className="block text-[15px] font-medium">上传一张想复刻的图</span>
                    <span className="mt-0.5 block text-[12.5px] text-graphite">街拍、秀场、截图都行。只用于这次分析，默认私密。</span>
                  </span>
                </button>
              )}

              <p className="eyebrow mb-2.5 mt-6">或者从这些开始</p>
              <div className="no-scrollbar -mx-5 flex snap-x-mandatory scroll-px-5 gap-2.5 overflow-x-auto px-5 py-1.5">
                {refs?.length === 0 && (
                  <p className="w-full rounded-2xl border border-dashed border-hair-2 px-4 py-6 text-center text-[12.5px] text-graphite">
                    预置参考图没加载出来。上传自己的图，或切到「一个场景」。
                  </p>
                )}
                {refs === null
                  ? Array.from({ length: 4 }).map((_, i) => <div key={i} className="skeleton h-[200px] w-[144px] shrink-0 rounded-2xl" />)
                  : refs.map((r) => {
                      const on = refId === r.id && !upload;
                      return (
                        <button
                          key={r.id}
                          onClick={() => {
                            setUpload(null);
                            setRefId(on ? null : r.id);
                          }}
                          aria-pressed={on}
                          className={`relative w-[144px] shrink-0 snap-start overflow-hidden rounded-2xl text-left transition-all duration-200 ${
                            on ? "ring-2 ring-ink ring-offset-2 ring-offset-paper" : ""
                          }`}
                        >
                          <RefImage r={r} className="h-[162px] w-full" />
                          <div className="bg-card px-2.5 py-2">
                            <p className="eyebrow text-[9.5px]">{SOURCE_TYPE[r.source_type] ?? r.source_type}</p>
                            <p className="mt-0.5 line-clamp-1 text-[12.5px] font-medium">{r.title.split(" · ").pop()}</p>
                          </div>
                          {on && (
                            <span className="absolute right-2 top-2 grid h-6 w-6 place-items-center rounded-full bg-ink text-paper">
                              <Icon name="check" size={14} />
                            </span>
                          )}
                        </button>
                      );
                    })}
              </div>
              {selectedRef && !upload && (
                <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mt-3 text-[12.5px] leading-relaxed text-graphite">
                  {selectedRef.caption}
                </motion.p>
              )}
            </motion.div>
          ) : (
            <motion.ul
              key="scene"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.22 }}
              className="mt-4 grid grid-cols-2 gap-2"
            >
              {SCENES.map((s, i) => {
                const on = scene === s.key;
                return (
                  <li key={s.key}>
                    <button
                      onClick={() => setScene(on ? null : s.key)}
                      aria-pressed={on}
                      className={`flex h-[76px] w-full flex-col justify-between rounded-2xl border px-3.5 py-3 text-left transition-colors duration-200 ${
                        on ? "border-ink bg-ink text-paper" : "border-hair bg-card hover:border-ink/40"
                      }`}
                    >
                      <span className="flex w-full items-baseline justify-between">
                        <span className="text-[15px] font-medium">{s.label}</span>
                        <span className={`font-mono text-[10px] ${on ? "text-paper/60" : "text-mute"}`}>{String(i + 1).padStart(2, "0")}</span>
                      </span>
                      <span className={`text-[12px] ${on ? "text-paper/70" : "text-graphite"}`}>{s.hint}</span>
                    </button>
                  </li>
                );
              })}
            </motion.ul>
          )}
        </AnimatePresence>
      </section>

      {/* 02 — style */}
      <section className="mt-9 px-5">
        <div className="flex items-baseline justify-between">
          <h2 className="flex items-baseline gap-2.5">
            <span className="eyebrow tnum">02</span>
            <span className="cn-title text-[17px]">风格占比</span>
          </h2>
          <button onClick={() => setMixOpen(true)} className="text-[13px] underline decoration-ink/30 underline-offset-4 hover:decoration-ink">
            {onboarded ? "调整" : "设定"}
          </button>
        </div>
        <button onClick={() => setMixOpen(true)} className="mt-3 block w-full rounded-2xl border border-hair bg-card px-4 py-3.5 text-left">
          <MixLine mix={styleMix} />
          <p className="mt-2.5 text-[12.5px] leading-relaxed text-graphite">{describeMix(styleMix)}</p>
        </button>
      </section>

      {/* 03 — weather */}
      <section className="mt-9 px-5">
        <h2 className="flex items-baseline gap-2.5">
          <span className="eyebrow tnum">03</span>
          <span className="cn-title text-[17px]">天气</span>
        </h2>
        <div className="no-scrollbar -mx-5 mt-3 flex gap-2 overflow-x-auto px-5">
          {WEATHER_PRESETS.map((w) => (
            <Chip key={w.label + w.city} active={weather.label === w.label && weather.city === w.city} onClick={() => setWeather(w)}>
              {w.city} · {w.label}
            </Chip>
          ))}
        </div>
      </section>

      <div className="fixed bottom-[calc(var(--tabbar-h)+env(safe-area-inset-bottom))] left-1/2 z-30 w-full max-w-[440px] -translate-x-1/2 bg-gradient-to-t from-paper via-paper/95 to-paper/0 px-5 pb-3 pt-6">
        <Button size="lg" className="w-full" disabled={!ready || busy} onClick={submit} icon="sparkle">
          {busy ? "正在生成" : ready ? "生成三套搭配" : mode === "reference" ? "先选一张参考图" : "先选一个场景"}
        </Button>
      </div>

      <MixSheet
        open={mixOpen}
        onClose={() => setMixOpen(false)}
        keys={keys.length ? keys : selectedStyles}
        mix={styleMix}
        onSave={(k, m) => {
          setStyles(k);
          setMix(m);
          setMixOpen(false);
        }}
      />
    </div>
  );
}
