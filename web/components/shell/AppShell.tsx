"use client";

import { MotionConfig } from "framer-motion";
import { usePathname } from "next/navigation";
import { TabBar } from "./TabBar";
import { ToastHost } from "@/components/ui/Toast";
import { useMounted } from "@/lib/useMounted";

// The look editor is an immersive sub-page: its own bottom bar replaces the tabs.
const HIDE_TABS = ["/onboarding", "/dev", "/looks"];

function ShellSkeleton() {
  return (
    <div className="px-5 pt-6" aria-busy="true">
      <div className="skeleton h-3 w-28 rounded" />
      <div className="skeleton mt-5 h-8 w-48 rounded" />
      <div className="skeleton mt-8 aspect-[4/5] w-full rounded-[22px]" />
    </div>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const showTabs = !HIDE_TABS.some((p) => pathname.startsWith(p));
  const mounted = useMounted();
  if (pathname.startsWith("/dev")) return <>{children}</>;
  return (
    <MotionConfig reducedMotion="user">
      {/* Desktop backdrop: the app is a phone-width column; the wordmark keeps the margins from feeling empty. */}
      <div aria-hidden className="pointer-events-none fixed inset-0 hidden overflow-hidden md:block">
        <div className="display absolute -left-6 top-1/2 -translate-y-1/2 select-none text-[22vw] italic leading-none text-ink/[0.035]">
          We
        </div>
        <div className="display absolute -right-10 top-1/2 -translate-y-1/2 select-none text-[22vw] italic leading-none text-ink/[0.035]">
          Muse
        </div>
        <div className="eyebrow absolute bottom-6 left-8 hidden lg:block">WeMuse · S0 Prototype · 2026</div>
        <div className="eyebrow absolute bottom-6 right-8 hidden lg:block">Mobile H5 · 390 × 844</div>
      </div>
      <div className="relative mx-auto min-h-dvh w-full max-w-[440px] bg-paper md:border-x md:border-hair md:shadow-[0_0_0_1px_rgba(20,20,20,0.02),0_30px_80px_-40px_rgba(20,20,20,0.25)]">
        <main className={showTabs ? "pb-[calc(var(--tabbar-h)+env(safe-area-inset-bottom)+8px)]" : ""}>
          {mounted ? children : <ShellSkeleton />}
        </main>
        {showTabs && <TabBar />}
        <ToastHost bottom={pathname.startsWith("/looks") ? 124 : showTabs ? 84 : 24} />
      </div>
    </MotionConfig>
  );
}
