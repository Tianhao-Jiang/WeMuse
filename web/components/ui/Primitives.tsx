"use client";

import Link from "next/link";
import { Icon, type IconName } from "./Icon";

type BtnProps = {
  children: React.ReactNode;
  variant?: "ink" | "ghost" | "line" | "lacquer";
  size?: "sm" | "md" | "lg";
  icon?: IconName;
  iconRight?: IconName;
  className?: string;
  href?: string;
} & Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, "className">;

const VARIANT = {
  ink: "bg-ink text-paper hover:bg-ink-2 disabled:bg-ink/30",
  lacquer: "bg-lacquer text-paper hover:brightness-110 disabled:opacity-40",
  line: "border border-ink/80 text-ink hover:bg-ink hover:text-paper disabled:opacity-40",
  ghost: "text-ink hover:bg-ink/5 disabled:opacity-40",
};
const SIZE = { sm: "hit relative h-9 px-3.5 text-[13px] gap-1.5", md: "h-11 px-5 text-[14px] gap-2", lg: "h-[52px] px-6 text-[15px] gap-2" };

export function Button({ children, variant = "ink", size = "md", icon, iconRight, className = "", href, ...rest }: BtnProps) {
  const cls = `inline-flex select-none items-center justify-center rounded-full font-medium transition-[background,color,transform,filter] duration-200 active:scale-[0.97] disabled:pointer-events-none ${VARIANT[variant]} ${SIZE[size]} ${className}`;
  const inner = (
    <>
      {icon && <Icon name={icon} size={size === "sm" ? 15 : 17} />}
      {children}
      {iconRight && <Icon name={iconRight} size={size === "sm" ? 15 : 17} />}
    </>
  );
  if (href) {
    return (
      <Link href={href} className={cls}>
        {inner}
      </Link>
    );
  }
  return (
    <button className={cls} {...rest}>
      {inner}
    </button>
  );
}

export function Chip({
  children,
  active,
  onClick,
  className = "",
  ...rest
}: { children: React.ReactNode; active?: boolean; onClick?: () => void; className?: string } & Omit<
  React.ButtonHTMLAttributes<HTMLButtonElement>,
  "className" | "onClick"
>) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`hit relative inline-flex h-9 items-center gap-1.5 whitespace-nowrap rounded-full border px-3.5 text-[13px] transition-colors duration-200 ${
        active ? "border-ink bg-ink text-paper" : "border-hair-2 text-ink hover:border-ink/60"
      } ${className}`}
      {...rest}
    >
      {children}
    </button>
  );
}

export function PageHeader({
  overline,
  title,
  en,
  right,
  children,
}: {
  overline: string;
  title: string;
  en?: string;
  right?: React.ReactNode;
  children?: React.ReactNode;
}) {
  return (
    <header className="px-5 pb-5 pt-[max(20px,env(safe-area-inset-top))]">
      <div className="flex items-center justify-between">
        <p className="eyebrow">{overline}</p>
        {right}
      </div>
      <h1 className="mt-4 flex items-baseline gap-3">
        <span className="cn-title text-[30px] leading-[1.1]">{title}</span>
        {en && <span className="display text-[26px] italic text-graphite">{en}</span>}
      </h1>
      {children}
    </header>
  );
}

export function Rule({ className = "" }: { className?: string }) {
  return <hr className={`border-0 border-t border-hair ${className}`} />;
}

export function SectionTitle({ index, title, action }: { index?: string; title: string; action?: React.ReactNode }) {
  return (
    <div className="flex items-end justify-between px-5 pb-3">
      <h2 className="flex items-baseline gap-2.5">
        {index && <span className="eyebrow tnum">{index}</span>}
        <span className="cn-title text-[17px]">{title}</span>
      </h2>
      {action}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="mx-5 rounded-2xl border border-dashed border-hair-2 px-5 py-8 text-center">
      <p className="eyebrow mb-2">暂时没连上</p>
      <p className="text-[14px] leading-relaxed text-graphite">{message}</p>
      {onRetry && (
        <Button variant="line" size="sm" className="mt-4" icon="refresh" onClick={onRetry}>
          重试
        </Button>
      )}
    </div>
  );
}
