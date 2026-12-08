import Link from "next/link";

export default function NotFound() {
  return (
    <div className="flex min-h-[70dvh] flex-col items-center justify-center px-8 text-center">
      <p className="display text-[96px] italic leading-none text-ink/15">404</p>
      <h1 className="cn-title mt-4 text-[22px]">这一页还没缝好</h1>
      <p className="mt-2 text-[14px] text-graphite">可能链接有误，或者这套搭配已经过期。</p>
      <Link href="/" className="mt-6 rounded-full bg-ink px-5 py-2.5 text-[14px] text-paper">
        回到今日
      </Link>
    </div>
  );
}
