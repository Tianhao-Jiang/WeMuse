"use client";

import { AnimatePresence, motion } from "framer-motion";
import { create } from "zustand";

type Toast = { id: number; text: string; tone?: "ink" | "lacquer" };
const useToasts = create<{ items: Toast[]; push: (t: Omit<Toast, "id">) => void; drop: (id: number) => void }>(
  (set) => ({
    items: [],
    push: (t) => {
      const id = Date.now() + Math.random();
      set((s) => ({ items: [...s.items.slice(-2), { ...t, id }] }));
      setTimeout(() => set((s) => ({ items: s.items.filter((x) => x.id !== id) })), 2600);
    },
    drop: (id) => set((s) => ({ items: s.items.filter((x) => x.id !== id) })),
  }),
);

export const toast = (text: string, tone: Toast["tone"] = "ink") => useToasts.getState().push({ text, tone });

export function ToastHost({ bottom = 84 }: { bottom?: number }) {
  const items = useToasts((s) => s.items);
  return (
    <div
      aria-live="polite"
      style={{ bottom: `calc(${bottom}px + env(safe-area-inset-bottom))` }}
      className="pointer-events-none fixed left-1/2 z-[70] flex w-full max-w-[440px] -translate-x-1/2 flex-col items-center gap-2 px-4"
    >
      <AnimatePresence>
        {items.map((t) => (
          <motion.div
            key={t.id}
            initial={{ opacity: 0, y: 12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8 }}
            transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
            className={`rounded-full px-4 py-2 text-[13px] text-paper shadow-lg ${t.tone === "lacquer" ? "bg-lacquer" : "bg-ink"}`}
          >
            {t.text}
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
