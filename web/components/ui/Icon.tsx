// Hand-drawn 24px line icons, so the UI doesn't wear a stock icon set.
export type IconName =
  | "sun" | "compass" | "plus" | "card" | "user" | "lock" | "unlock" | "swap" | "arrow-right"
  | "arrow-left" | "close" | "heart" | "heart-fill" | "calendar" | "check" | "upload" | "sparkle"
  | "chevron-down" | "chevron-right" | "refresh" | "send" | "download" | "edit" | "x-mark" | "arrow-up"
  | "camera" | "image" | "trash" | "info";

const P: Record<IconName, React.ReactNode> = {
  sun: (<><circle cx="12" cy="12" r="4" /><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4" /></>),
  compass: (<><circle cx="12" cy="12" r="9" /><path d="M15.5 8.5l-2 5-5 2 2-5z" /></>),
  plus: <path d="M12 5v14M5 12h14" />,
  card: (<><rect x="3.5" y="5" width="17" height="14" rx="1.5" /><path d="M7 15h5M7 11.5h2.5" /><circle cx="15.5" cy="10.5" r="1.8" /></>),
  user: (<><circle cx="12" cy="8.5" r="3.5" /><path d="M5 20c.8-3.6 3.6-5.5 7-5.5s6.2 1.9 7 5.5" /></>),
  lock: (<><rect x="5.5" y="10.5" width="13" height="9.5" rx="1.2" /><path d="M8.5 10.5V7.8a3.5 3.5 0 017 0v2.7" /></>),
  unlock: (<><rect x="5.5" y="10.5" width="13" height="9.5" rx="1.2" /><path d="M8.5 10.5V7.8a3.5 3.5 0 016.8-1.2" /></>),
  swap: <path d="M7 7h11l-3-3M17 17H6l3 3" />,
  "arrow-right": <path d="M5 12h14M13 6l6 6-6 6" />,
  "arrow-left": <path d="M19 12H5M11 6l-6 6 6 6" />,
  "arrow-up": <path d="M12 19V5M6 11l6-6 6 6" />,
  close: <path d="M6 6l12 12M18 6L6 18" />,
  "x-mark": <path d="M7 7l10 10M17 7L7 17" />,
  heart: <path d="M12 19.5s-7-4.3-7-9.3A3.9 3.9 0 0112 8a3.9 3.9 0 017 2.2c0 5-7 9.3-7 9.3z" />,
  "heart-fill": <path d="M12 19.5s-7-4.3-7-9.3A3.9 3.9 0 0112 8a3.9 3.9 0 017 2.2c0 5-7 9.3-7 9.3z" fill="currentColor" />,
  calendar: (<><rect x="4" y="5.5" width="16" height="14" rx="1.2" /><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4" /></>),
  check: <path d="M5 12.5l4.2 4.2L19 7" />,
  upload: (<><path d="M12 15.5V4.5M7.5 9L12 4.5 16.5 9" /><path d="M4.5 15v3.5a1 1 0 001 1h13a1 1 0 001-1V15" /></>),
  sparkle: <path d="M12 3.5l1.6 5.2 5.4 1.8-5.4 1.8L12 17.5l-1.6-5.2L5 10.5l5.4-1.8zM18.5 16l.6 1.9 1.9.6-1.9.6-.6 1.9-.6-1.9-1.9-.6 1.9-.6z" />,
  "chevron-down": <path d="M6 9.5l6 6 6-6" />,
  "chevron-right": <path d="M9.5 6l6 6-6 6" />,
  refresh: (<><path d="M19.5 12a7.5 7.5 0 11-2.2-5.3" /><path d="M19.5 4.5v4h-4" /></>),
  send: <path d="M4.5 12h14M13 6.5l5.5 5.5-5.5 5.5" />,
  download: (<><path d="M12 4.5v11M7.5 11L12 15.5 16.5 11" /><path d="M4.5 19.5h15" /></>),
  edit: <path d="M5 19l1-4L15.5 5.5l3 3L9 18zM13.5 7.5l3 3" />,
  camera: (<><path d="M3 8h4l1.8-3h6.4L17 8h4v12H3z" /><circle cx="12" cy="13.5" r="3.6" /></>),
  image: (<><rect x="4" y="4.5" width="16" height="15" rx="1.2" /><circle cx="9" cy="9.5" r="1.6" /><path d="M4.5 17l4.5-4.5 3.5 3.5 2.5-2.5 4.5 4.5" /></>),
  trash: <path d="M5 7h14M10 7V5h4v2M7 7l1 12.5h8L17 7" />,
  info: (<><circle cx="12" cy="12" r="9" /><path d="M12 11v5.5M12 7.8v.4" /></>),
};

export function Icon({
  name,
  size = 20,
  strokeWidth = 1.4,
  className,
}: {
  name: IconName;
  size?: number;
  strokeWidth?: number;
  className?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
      className={className}
    >
      {P[name]}
    </svg>
  );
}
