"use client";

import { AnimatePresence, motion, useDragControls } from "framer-motion";
import { useEffect, useRef } from "react";
import { Icon } from "./Icon";

/** Bottom drawer. Drag the grabber down to dismiss; Esc closes; focus moves into the sheet. */
export function Sheet({
  open,
  onClose,
  title,
  overline,
  children,
  footer,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  overline?: string;
  children: React.ReactNode;
  footer?: React.ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const controls = useDragControls();
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    setTimeout(() => ref.current?.focus(), 50);
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = prev;
    };
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50 flex justify-center">
          <motion.button
            aria-label="关闭"
            className="absolute inset-0 bg-ink/35"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.div
            ref={ref}
            tabIndex={-1}
            role="dialog"
            aria-modal="true"
            aria-label={title}
            className="absolute bottom-0 flex max-h-[86dvh] w-full max-w-[440px] flex-col rounded-t-[22px] bg-paper outline-none"
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", stiffness: 380, damping: 38 }}
            drag="y"
            dragListener={false}
            dragControls={controls}
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0, bottom: 0.6 }}
            onDragEnd={(_, info) => {
              if (info.offset.y > 120 || info.velocity.y > 600) onClose();
            }}
          >
            <div className="flex cursor-grab touch-none justify-center pt-2.5 pb-1" onPointerDown={(e) => controls.start(e)}>
              <span className="h-1 w-9 rounded-full bg-ink/15" />
            </div>
            <header className="flex touch-none items-start justify-between px-5 pb-3 pt-2" onPointerDown={(e) => controls.start(e)}>
              <div>
                {overline && <p className="eyebrow mb-1">{overline}</p>}
                <h2 className="cn-title text-[19px]">{title}</h2>
              </div>
              <button
                onClick={onClose}
                aria-label="关闭"
                className="-mr-2 grid h-10 w-10 place-items-center rounded-full text-graphite hover:bg-ink/5"
              >
                <Icon name="close" size={18} />
              </button>
            </header>
            <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 pb-5">
              {children}
            </div>
            {footer && <div className="border-t border-hair px-5 py-3 pb-[max(12px,env(safe-area-inset-bottom))]">{footer}</div>}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
