"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { kb } from "@/lib/kb-api";
import type { ImageParse, ScanOptions } from "@/lib/kb-types";
import { Crop, cut, full, type Frame } from "./Crop";
import { IntentSwitch, type Intent } from "./Intent";
import { Matches } from "./Matches";

type Selection = { frame: Frame; parsed: ImageParse; options: ScanOptions; url: string; external: boolean; sample: boolean };
const sides = [
  { left: .055, top: .38, right: .53, bottom: .93 },
  { left: .51, top: .38, right: .945, bottom: .93 },
];
const initial = { left: .14, top: .12, right: .86, bottom: .84 };
const example = { left: .25, top: 0, right: .75, bottom: .73 };
const button = "flex min-h-12 items-center justify-center rounded-[2px] text-sm font-semibold disabled:opacity-50";

export default function ScanPage() {
  return <Suspense><Scan /></Suspense>;
}

function Scan() {
  const params = useSearchParams();
  const [intent, setIntent] = useState<Intent>(params.get("intent") === "style" ? "style" : "search");
  const styling = intent === "style";
  const [photo, setPhoto] = useState<HTMLImageElement>();
  const [frame, setFrame] = useState<Frame>(initial);
  const [pieces, setPieces] = useState<Selection[]>([]);
  const [active, setActive] = useState(0);
  const [editing, setEditing] = useState(true);
  const selection = editing ? undefined : pieces[active];
  const previews = useRef(new Set<string>());
  const [external, setExternal] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const task = useRef<AbortController | null>(null);
  const camera = useRef<HTMLInputElement>(null);
  const album = useRef<HTMLInputElement>(null);

  useEffect(() => () => task.current?.abort(), []);
  useEffect(() => () => { if (photo?.src.startsWith("blob:")) URL.revokeObjectURL(photo.src); }, [photo]);
  useEffect(() => {
    const urls = previews.current;
    return () => urls.forEach(url => URL.revokeObjectURL(url));
  }, []);

  function edit(index: number) {
    setExternal(false);
    setError("");
    setActive(index);
    setFrame(pieces[index]?.frame ?? sides[pieces[0].frame.left + pieces[0].frame.right <= 1 ? 1 : 0]);
    setEditing(true);
    window.scrollTo(0, 0);
  }

  function back() {
    task.current?.abort();
    setError("");
    setExternal(false);
    setBusy(false);
    if (busy) return;
    if (selection) return edit(active);
    previews.current.forEach(url => URL.revokeObjectURL(url));
    previews.current.clear();
    setPieces([]);
    setActive(0);
    setPhoto(undefined);
    window.scrollTo(0, 0);
  }

  async function open(file?: File) {
    if (file && (!/^image\/(jpeg|png|webp|heic|heif)$/i.test(file.type) || file.size > 32 * 1024 ** 2)) {
      setError("请选择 32 MB 以内的 JPG、PNG、WebP 或设备支持的 HEIC 照片。");
      return;
    }
    const controller = new AbortController();
    task.current = controller;
    setBusy(true);
    setError("");
    const img = new Image();
    img.src = file ? URL.createObjectURL(file) : "/refs/ref_01.jpg";
    try {
      await img.decode();
      if (controller.signal.aborted) { URL.revokeObjectURL(img.src); return; }
      setPhoto(img);
      setFrame(file ? initial : example);
      window.scrollTo(0, 0);
    } catch {
      URL.revokeObjectURL(img.src);
      if (!controller.signal.aborted) setError("这张照片无法打开，试试 JPG 或截图。");
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  async function identify() {
    if (!photo || busy) return;
    const controller = new AbortController();
    task.current = controller;
    setBusy(true);
    setError("");
    const timer = setTimeout(() => controller.abort("timeout"), external ? 65000 : 15000);
    try {
      const crop = await cut(photo, frame);
      const [parsed, options] = await Promise.all([
        kb.parseImage(crop, external, true, controller.signal), kb.scanOptions(controller.signal),
      ]);
      if (!controller.signal.aborted) {
        const url = URL.createObjectURL(crop);
        if (pieces[active]) {
          URL.revokeObjectURL(pieces[active].url);
          previews.current.delete(pieces[active].url);
        }
        previews.current.add(url);
        const updated = pieces.slice();
        updated[active] = {
          parsed, options, url, external, frame,
          sample: frame === example && parsed.mode === "palette",
        };
        setPieces(updated);
        setEditing(false);
        window.scrollTo(0, 0);
      }
    } catch (e) {
      if (!controller.signal.aborted) {
        controller.abort();
        setError((e as Error).message);
      }
    } finally {
      clearTimeout(timer);
      if (controller.signal.reason === "timeout") setError("识别超时，请稍后重试或关闭第三方识别。");
      if (task.current === controller) setBusy(false);
    }
  }

  function pick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (file) void open(file);
  }

  return (
    <div className="px-5 max-[359px]:px-4 pb-12 pt-[max(8px,env(safe-area-inset-top))]">
      <nav className="flex min-h-12 items-center justify-between border-b border-ink text-[13px]">
        {photo || busy ? <button className="min-h-11" onClick={back}>← {busy ? "取消" : selection ? "重新框选" : "换照片"}</button>
          : <Link href="/" className="flex min-h-11 items-center">← 发现</Link>}
        <span className="brandmark text-lg">WEMUSE.</span>
        {selection && pieces.length === 1
          ? <button className="min-h-11 text-xs font-medium text-ink hover:underline underline-offset-4" onClick={() => edit(1)} aria-label="同图再选一件">＋ <span className="max-[359px]:hidden">同图</span>再选一件</button>
          : <span className="meta text-graphite">0{selection ? 3 : photo ? 2 : 1} / 03</span>}
      </nav>
      {(pieces.length === 2 || (editing && pieces.length === 1)) && <div className="mt-3 grid grid-cols-2 gap-2">
        {pieces.map((piece, i) => (
          <button key={piece.parsed.image_id} disabled={busy} aria-pressed={!!selection && active === i}
            onClick={() => { setActive(i); setEditing(false); setError(""); setExternal(false); }}
            className="flex min-h-11 items-center gap-2 border border-hair px-2 text-[13px] aria-pressed:border-ink aria-pressed:font-bold">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={piece.url} alt="" className="size-8 object-cover" />
            第{["一", "二"][i]}件
          </button>
        ))}
        {pieces.length === 1 && <button disabled={busy || active === 1} onClick={() => edit(1)}
          className="min-h-11 border border-dashed border-hair-2 text-[13px] text-accent">{active === 1 ? "正在框选第二件" : "＋ 同图再选一件"}</button>}
      </div>}
      {pieces.map((piece, index) => (
        <div key={piece.parsed.image_id} hidden={editing || index !== active}>
          <Matches {...piece} intent={intent} setIntent={setIntent} />
        </div>
      ))}
      {selection ? null : photo ? (
        <>
          <h1 className="cn-title mt-5 text-[24px]">框住想找的那一件</h1>
          <p className="mt-1 text-xs text-graphite">拖动四角调整，尽量避开脸和背景。</p>
          <div role="group" aria-label="快速框选" className="my-2 flex gap-1.5 text-[13px]">
            {[...sides, full].map((preset, i) => (
              <button key={i} disabled={busy} aria-pressed={frame === preset} onClick={() => setFrame(preset)}
                className="min-h-10 rounded-[2px] border border-transparent bg-paper-2 px-3 hover:border-hair-2 aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-white">
                {["左侧衣服", "右侧衣服", "用全图"][i]}
              </button>
            ))}
          </div>
          <div inert={busy}><Crop photo={photo} frame={frame} change={setFrame} /></div>
          <label className="mt-4 flex min-h-11 items-center gap-2 text-[13px]">
            <input type="checkbox" className="size-4 accent-accent" checked={external} disabled={busy}
              onChange={(e) => setExternal(e.target.checked)} />
            允许第三方模型识别这件衣服的细节
          </label>
          <button disabled={busy} onClick={identify} className={button + " w-full bg-ink text-white hover:bg-ink-2"}>
            {busy ? external ? "正在识别细节，可能需要一分钟…" : "正在识别选区…" : styling ? "看风格与搭配 →" : "识别这件衣服 →"}
          </button>
          <details className="text-xs leading-5 text-graphite">
            <summary className="cursor-pointer py-3">照片怎么处理？</summary>
            <p>仅将框内画面上传到 WeMuse 服务端，识别特征 24 小时后失效。勾选第三方识别后，选区也会交给模型服务商处理。联网找款使用你选定的搜词。</p>
          </details>
        </>
      ) : (
        <>
          <IntentSwitch value={intent} onChange={setIntent} />
          <h1 className="cn-title mt-5 text-[25px] leading-tight">{styling ? "这件衣服，怎么搭？" : "想找哪件衣服？"}</h1>
          <p className="mb-4 mt-2 text-[13px] text-graphite">
            {styling ? "拍一件已有的衣服，看两套穿法，再换一件比一比。" : "框出喜欢的单品，确认细节后按词找相似款。"}
          </p>
          <input hidden ref={camera} type="file" accept="image/*" capture="environment" onChange={pick} />
          <input hidden ref={album} type="file" accept="image/jpeg,image/png,image/webp,image/heic,image/heif" onChange={pick} />
          <div className="mt-3 grid grid-cols-2 gap-2">
            <button disabled={busy} className={button + " bg-ink text-white"} onClick={() => camera.current?.click()}>拍照</button>
            <button disabled={busy} className={button + " border border-ink"} onClick={() => album.current?.click()}>从相册选</button>
          </div>
          <button disabled={busy} onClick={() => open()} className="group mt-6 block w-full text-left">
            <div className="relative">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src="/refs/ref_01.jpg" alt="黑色长大衣，内搭白衬衫与黑色长裤" className="h-[clamp(220px,38dvh,360px)] w-full bg-accent-soft object-contain" />
              <span className="absolute bottom-3 left-3 bg-card px-3 py-2 font-mono text-[11px]">01 / THE OVERCOAT</span>
            </div>
            <span className="flex min-h-12 items-center justify-between gap-2 text-[13px]">
              <span>{styling ? "看肩线，也看衣摆落在哪里。" : "用这件长大衣试试找款。"}</span><span className="shrink-0 font-semibold text-ink underline underline-offset-4">试试这张 ↗</span>
            </span>
          </button>
          <Link href="/ask?mode=image" className="mt-3 flex min-h-11 items-center justify-center text-[13px] text-graphite">想拆解整套穿搭？去问搭 →</Link>
        </>
      )}
      {selection && <Link href="/" className="mt-6 flex min-h-12 items-center justify-between border-t border-hair text-[13px] text-graphite">
        回到发现，继续穿搭练习 <span aria-hidden="true">→</span>
      </Link>}
      {error && <p role="alert" className="mt-3 text-sm text-amber">{error}</p>}
    </div>
  );
}
