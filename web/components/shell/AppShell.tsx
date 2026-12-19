"use client";

import { MotionConfig } from "framer-motion";
import { usePathname } from "next/navigation";
import { TabBar } from "./TabBar";
import { ToastHost } from "@/components/ui/Toast";
import { useMounted } from "@/lib/useMounted";

// The look editor is an immersive sub-page: its own bottom bar replaces the tabs.
const HIDE_TABS = ["/onboarding", "/dev", "/looks", "/ask", "/scan"];

function ShellSkeleton() {
  return (
    <div className="px-5 pt-6" aria-busy="true">
      <div className="skeleton h-3 w-28 rounded" />
      <div className="skeleton mt-5 h-8 w-48 rounded" />
      <div className="skeleton mt-8 aspect-[4/5] w-full rounded-[2px]" />
    </div>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const showTabs = !HIDE_TABS.some((p) => pathname.startsWith(p));
  const mounted = useMounted();
  const showDemoNote = /^\/(ask|brands|people|outfits|events|topics)(\/|$)/.test(pathname);
  if (pathname.startsWith("/dev")) return <>{children}</>;
  return (
    <MotionConfig reducedMotion="user">
      {/* Desktop backdrop: the app is a phone-width column; the wordmark keeps the margins from feeling empty. */}
      <div aria-hidden className="pointer-events-none fixed inset-0 hidden overflow-hidden md:block">
        <div className="brandmark absolute -left-4 top-1/2 -translate-y-1/2 select-none text-[19vw] leading-none text-ink/[0.04]">
          WE
        </div>
        <div className="brandmark absolute -right-6 top-1/2 -translate-y-1/2 select-none text-[19vw] leading-none text-ink/[0.04]">
          MUSE
        </div>
        <div className="meta absolute bottom-6 left-8 hidden text-mute lg:block">WeMuse · Style Studies · v2</div>
        <div className="meta absolute bottom-6 right-8 hidden text-mute lg:block">Public Demo</div>
      </div>
      <div className="relative mx-auto min-h-dvh w-full max-w-[440px] bg-paper md:border-x md:border-hair">
        <main className={showTabs ? "pb-[calc(var(--tabbar-h)+env(safe-area-inset-bottom)+8px)]" : ""}>
          {showDemoNote && (
            <p className="bg-accent-soft px-5 py-2 text-xs leading-5 text-graphite">
              公开演示 · 人物、场次、品牌和价位均为虚构示例。
            </p>
          )}
          {mounted ? children : <ShellSkeleton />}
        </main>
        {showTabs && <TabBar />}
        <ToastHost bottom={pathname.startsWith("/looks") ? 124 : showTabs ? 84 : 24} />
      </div>
    </MotionConfig>
  );
}
