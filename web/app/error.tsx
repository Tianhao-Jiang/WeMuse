"use client";

export default function Error({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <div className="flex min-h-[70dvh] flex-col items-center justify-center px-8 text-center">
      <p className="eyebrow">出了点问题</p>
      <h1 className="cn-title mt-3 text-[22px]">页面没能显示出来</h1>
      <p className="mt-2 max-w-[300px] text-[13px] leading-relaxed text-graphite">{error.message}</p>
      <button onClick={reset} className="mt-6 rounded-full bg-ink px-5 py-2.5 text-[14px] text-paper">
        再试一次
      </button>
    </div>
  );
}
