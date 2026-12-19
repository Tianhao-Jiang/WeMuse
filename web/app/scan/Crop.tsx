import { useRef, type PointerEvent } from "react";

export type Frame = { left: number; top: number; right: number; bottom: number };
export const full = { left: 0, top: 0, right: 1, bottom: 1 };
const corners = { nw: "左上", ne: "右上", sw: "左下", se: "右下" };
type Grip = keyof typeof corners | "move";
type Drag = { id: number; grip: Grip; frame: Frame; x: number; y: number };
const limit = (x: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, x));

function shift({ left, top, right, bottom }: Frame, grip: Grip, dx: number, dy: number) {
  if (grip === "move") {
    dx = limit(dx, -left, 1 - right);
    dy = limit(dy, -top, 1 - bottom);
    return { left: left + dx, top: top + dy, right: right + dx, bottom: bottom + dy };
  }
  return {
    left: grip.includes("w") ? limit(left + dx, 0, right - .14) : left,
    top: grip.includes("n") ? limit(top + dy, 0, bottom - .14) : top,
    right: grip.includes("e") ? limit(right + dx, left + .14, 1) : right,
    bottom: grip.includes("s") ? limit(bottom + dy, top + .14, 1) : bottom,
  };
}

export function Crop({ photo, frame, change }: {
  photo: HTMLImageElement; frame: Frame; change: (frame: Frame) => void;
}) {
  const drag = useRef<Drag | null>(null);
  const { left, top, right, bottom } = frame;
  const controls = (grip: Grip) => ({
    onPointerDown: (e: PointerEvent<HTMLButtonElement>) => {
      if (!e.isPrimary) return;
      e.currentTarget.setPointerCapture(e.pointerId);
      drag.current = { grip, frame, id: e.pointerId, x: e.clientX, y: e.clientY };
    },
    onLostPointerCapture: () => { drag.current = null; },
    onKeyDown: (e: React.KeyboardEvent) => {
      const dx = e.key === "ArrowRight" ? .02 : e.key === "ArrowLeft" ? -.02 : 0;
      const dy = e.key === "ArrowDown" ? .02 : e.key === "ArrowUp" ? -.02 : 0;
      if (!dx && !dy) return;
      e.preventDefault();
      change(shift(frame, grip, dx, dy));
    },
  });
  return (
    <div
      className="relative mx-auto touch-none select-none"
      style={{ width: `min(100%, ${48 * photo.naturalWidth / photo.naturalHeight}dvh)` }}
      onPointerMove={(e) => {
        const d = drag.current;
        if (!d || d.id !== e.pointerId) return;
        const { width, height } = e.currentTarget.getBoundingClientRect();
        change(shift(d.frame, d.grip, (e.clientX - d.x) / width, (e.clientY - d.y) / height));
      }}
    >
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={photo.src} alt="待框选的穿搭" draggable={false} className="block w-full" />
      <div className="pointer-events-none absolute inset-0 bg-black/50"
        style={{ clipPath: `polygon(evenodd,0 0,100% 0,100% 100%,0 100%,0 0,${left*100}% ${top*100}%,${right*100}% ${top*100}%,${right*100}% ${bottom*100}%,${left*100}% ${bottom*100}%,${left*100}% ${top*100}%)` }} />
      <div className="absolute border border-white/90" style={{
        left: left * 100 + "%", top: top * 100 + "%", width: (right-left)*100 + "%", height: (bottom-top)*100 + "%",
      }}>
        <button aria-label="移动选框" className="absolute inset-0 cursor-move" {...controls("move")} />
        {(Object.keys(corners) as (keyof typeof corners)[]).map((key) => (
          <button key={key} aria-label={`调整${corners[key]}角`} {...controls(key)}
            className="absolute grid size-11 -translate-x-1/2 -translate-y-1/2 place-items-center"
            style={{ left: key.includes("w") ? 0 : "100%", top: key.includes("n") ? 0 : "100%", cursor: key + "-resize" }}>
            <span className="size-3.5 border-2 border-white bg-ink" />
          </button>
        ))}
      </div>
    </div>
  );
}

export async function cut(photo: HTMLImageElement, frame: Frame) {
  const { left, top, right, bottom } = frame;
  const w = photo.naturalWidth, h = photo.naturalHeight;
  const width = (right-left)*w, height = (bottom-top)*h;
  if (Math.min(width, height) < 24) throw new Error("选区太小，请扩大范围或换一张更清晰的照片。");
  const scale = Math.min(1, 1280 / Math.max(width, height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("浏览器无法处理图片，请换一张试试。");
  ctx.fillStyle = "white";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(photo, left*w, top*h, width, height, 0, 0, canvas.width, canvas.height);
  const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", .9));
  if (!blob) throw new Error("裁剪失败，请重新选图。");
  return new File([blob], "selection.jpg", { type: "image/jpeg" });
}
