"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";

// v2: four flat tabs, a 2px ink rule marks the active one. Legacy tools (复刻 / 名片 / 今日) live under 我的.
const TABS: { href: string; label: string; en: string; match: (p: string) => boolean }[] = [
  { href: "/", label: "发现", en: "NOW", match: (p) => p === "/" || p.startsWith("/trends") || p.startsWith("/outfits") || p.startsWith("/people") },
  { href: "/ask", label: "问搭", en: "ASK", match: (p) => p.startsWith("/ask") },
  { href: "/brands", label: "品牌", en: "BRANDS", match: (p) => p.startsWith("/brands") },
  {
    href: "/me",
    label: "我的",
    en: "ME",
    match: (p) => ["/me", "/create", "/looks", "/muse", "/today", "/explore"].some((x) => p.startsWith(x)),
  },
];

export function TabBar() {
  const pathname = usePathname();
  return (
    <nav
      aria-label="主导航"
      className="fixed bottom-0 left-1/2 z-40 w-full max-w-[440px] -translate-x-1/2 border-t border-hair bg-paper/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-md"
    >
      <ul className="grid h-[var(--tabbar-h)] grid-cols-4">
        {TABS.map((t) => {
          const active = t.match(pathname);
          return (
            <li key={t.href} className="relative">
              {active && (
                <motion.span
                  layoutId="tab-rule"
                  className="absolute inset-x-5 -top-px h-[2px] bg-ink"
                  transition={{ duration: 0.18, ease: [0.2, 0, 0, 1] }}
                />
              )}
              <Link
                href={t.href}
                aria-current={active ? "page" : undefined}
                className={`flex h-full flex-col items-center justify-center gap-0.5 transition-colors ${
                  active ? "text-ink" : "text-mute hover:text-ink"
                }`}
              >
                <span className={`text-[13px] ${active ? "font-bold" : "font-medium"}`}>{t.label}</span>
                <span className="meta text-[9px] tracking-[0.12em]">{t.en}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
