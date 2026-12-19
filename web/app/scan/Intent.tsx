export type Intent = "style" | "search";

export function IntentSwitch({ value, onChange }: { value: Intent; onChange: (intent: Intent) => void }) {
  return (
    <div role="group" aria-label="想了解什么" className="mt-4 grid grid-cols-2 gap-1 bg-accent-soft p-1">
      {(["style", "search"] as const).map(key => (
        <button key={key} aria-pressed={value === key} onClick={() => onChange(key)}
          className="min-h-11 rounded-[2px] text-sm font-medium text-graphite aria-pressed:bg-ink aria-pressed:text-white">
          {key === "style" ? "怎么搭" : "找相似款"}
        </button>
      ))}
    </div>
  );
}
