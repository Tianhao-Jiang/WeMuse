"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";
import { Icon, type IconName } from "@/components/ui/Icon";

const TABS: { href: string; label: string; icon: IconName; match: (p: string) => boolean }[] = [
  { href: "/", label: "今日", icon: "sun", match: (p) => p === "/" },
  { href: "/explore", label: "探索", icon: "compass", match: (p) => p.startsWith("/explore") },
  { href: "/create", label: "复刻", icon: "plus", match: (p) => p.startsWith("/create") || p.startsWith("/looks") },
  { href: "/muse", label: "名片", icon: "card", match: (p) => p.startsWith("/muse") },
  { href: "/me", label: "我的", icon: "user", match: (p) => p.startsWith("/me") },
];

export function TabBar() {
  const pathname = usePathname();
  return (
    <nav
      aria-label="主导航"
      className="fixed bottom-0 left-1/2 z-40 w-full max-w-[440px] -translate-x-1/2 border-t border-hair bg-paper/92 backdrop-blur-md pb-[env(safe-area-inset-bottom)]"
    >
      <ul className="grid h-[var(--tabbar-h)] grid-cols-[1fr_1fr_auto_1fr_1fr] items-center px-1">
        {TABS.map((t) => {
          const active = t.match(pathname);
          if (t.icon === "plus") {
            return (
              <li key={t.href} className="flex justify-center">
                <Link
                  href={t.href}
                  aria-current={active ? "page" : undefined}
                  className="group mx-1 flex h-11 items-center gap-1 whitespace-nowrap rounded-full bg-ink px-4 text-[13px] font-medium text-paper transition-transform active:scale-95"
                >
                  <Icon name="plus" size={14} />
                  {t.label}
                </Link>
              </li>
            );
          }
          return (
            <li key={t.href} className="flex justify-center">
              <Link
                href={t.href}
                aria-current={active ? "page" : undefined}
                className={`relative flex h-12 w-14 flex-col items-center justify-center gap-1 text-[11px] transition-colors ${
                  active ? "text-ink" : "text-mute hover:text-graphite"
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="tab-dot"
                    className="absolute -top-[9px] h-[3px] w-5 rounded-full bg-ink"
                    transition={{ type: "spring", stiffness: 500, damping: 40 }}
                  />
                )}
                <Icon name={t.icon} size={20} strokeWidth={active ? 1.6 : 1.3} />
                <span className={active ? "font-medium" : ""}>{t.label}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
