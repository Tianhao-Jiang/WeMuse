"use client";

import { useEffect, useRef, useState } from "react";
import { kb } from "@/lib/kb-api";
import type { ImageParse, KbCategory } from "@/lib/kb-types";
import { CATEGORY_LABEL, subLabel } from "@/lib/kb-labels";

const CATS: KbCategory[] = ["outer", "top", "bottom", "onepiece", "shoes", "bag", "accessory"];

/** Upload → server parses (VLM if allowed and configured, palette otherwise) → user fixes → ask. The full image is sent to WeMuse for processing. */
export function ImageParser({ onConfirm, onCancel }: { onConfirm: (imageId: string, query: string) => void; onCancel: () => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [allow, setAllow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [parse, setParse] = useState<ImageParse | null>(null);

  useEffect(() => () => void (preview && URL.revokeObjectURL(preview)), [preview]);

  async function pick(file: File) {
    setError(null);
    setParse(null);
    setPreview(URL.createObjectURL(file));
    setBusy(true);
    try {
      setParse(await kb.parseImage(file, allow));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function setCategory(obsId: string, category: KbCategory) {
    if (!parse) return;
    try {
      setParse(await kb.patchImage(parse.image_id, { version: parse.version, items: [{ observation_id: obsId, category }] }));
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <section className="px-5">
      <div className="flex items-baseline justify-between">
        <p className="meta text-mute">SCAN · 识图拆单品</p>
        <button onClick={onCancel} className="meta text-mute hover:text-ink">
          关闭
        </button>
      </div>
      <h2 className="cn-title mt-1 text-[20px]">传一张穿搭截图</h2>
      <p className="mt-1.5 text-[12.5px] leading-relaxed text-graphite">整张图会上传到 WeMuse 服务端分析。只保留颜色和单品特征，24 小时后失效。</p>

      <label className="mt-3 flex items-start gap-2 text-[12.5px] text-graphite">
        <input type="checkbox" checked={allow} onChange={(e) => setAllow(e.target.checked)} className="mt-[3px] accent-[var(--accent)]" />
        <span>允许发给第三方模型识别（不保存原图）。不勾选时只由 WeMuse 取色，你来确认单品。</span>
      </label>

      <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={(e) => e.target.files?.[0] && pick(e.target.files[0])} />

      <div className="mt-3 grid grid-cols-[112px_1fr] gap-3">
        <button
          onClick={() => input.current?.click()}
          className="relative flex aspect-[3/4] items-center justify-center overflow-hidden rounded-[2px] border border-dashed border-hair-2 bg-card text-[12px] text-mute hover:border-ink"
        >
          {preview ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={preview} alt="你上传的图" className="absolute inset-0 h-full w-full object-cover" />
          ) : (
            "选择图片"
          )}
          {parse?.items.map((it, i) =>
            it.bbox ? (
              <span
                key={it.observation_id}
                className="absolute border border-white/90 outline outline-1 outline-black/40"
                style={{ left: `${it.bbox[0] * 100}%`, top: `${it.bbox[1] * 100}%`, width: `${it.bbox[2] * 100}%`, height: `${it.bbox[3] * 100}%` }}
              >
                <span className="meta absolute -left-px -top-4 bg-ink px-1 text-[9px] text-white">{String(i + 1).padStart(2, "0")}</span>
              </span>
            ) : null,
          )}
        </button>
        <div className="min-w-0">
          {busy && <p className="meta text-accent">正在读颜色和单品…</p>}
          {error && <p className="text-[12.5px] text-amber">{error}</p>}
          {parse && (
            <>
              <div className="flex h-4 overflow-hidden rounded-[1px]">
                {parse.palette.map((h) => (
                  <span key={h} className="flex-1" style={{ background: h }} />
                ))}
              </div>
              <p className="meta mt-2 text-mute">{parse.mode === "vlm" ? "模型识别 · 待你确认" : "本地配色 · 请指认单品"}</p>
              <ul className="mt-2 space-y-2">
                {parse.items.map((it, i) => (
                  <li key={it.observation_id} className="text-[12.5px]">
                    <div className="flex items-center gap-1.5">
                      <span className="meta text-mute">{String(i + 1).padStart(2, "0")}</span>
                      {it.colors[0] && <span className="h-3 w-3 rounded-full ring-1 ring-black/10" style={{ background: it.colors[0].hex }} />}
                      <span className="font-semibold">
                        {it.category ? subLabel(it.category, it.subcategory ?? "other") : "未确定品类"}
                      </span>
                      {it.evidence === "user_described" && <span className="meta text-accent">已确认</span>}
                    </div>
                    <div className="no-scrollbar mt-1 flex gap-1 overflow-x-auto">
                      {CATS.map((c) => (
                        <button
                          key={c}
                          onClick={() => setCategory(it.observation_id, c)}
                          className={`shrink-0 rounded-[2px] border px-1.5 py-0.5 text-[11px] ${it.category === c ? "border-ink bg-ink text-white" : "border-hair text-graphite"}`}
                        >
                          {CATEGORY_LABEL[c]}
                        </button>
                      ))}
                    </div>
                  </li>
                ))}
              </ul>
              {parse.questions[0] && <p className="mt-2 text-[12px] text-graphite">{parse.questions[0].prompt}</p>}
            </>
          )}
        </div>
      </div>

      {parse && (
        <div className="mt-4 grid grid-cols-2 gap-2">
          <button onClick={() => onConfirm(parse.image_id, "找这张图里单品的平替")} className="h-11 rounded-[2px] bg-ink text-[13.5px] font-semibold text-white">
            找平替
          </button>
          <button onClick={() => onConfirm(parse.image_id, "这张图像谁的造型，库里有相似的吗")} className="h-11 rounded-[2px] border border-ink text-[13.5px] font-semibold">
            找相似造型
          </button>
        </div>
      )}
    </section>
  );
}
