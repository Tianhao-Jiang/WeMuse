// Small colour helpers for type-led cards (no photos in the repo, so colour carries the image).

export function hexToRgb(hex: string): [number, number, number] {
  const h = hex.replace("#", "");
  const n = h.length === 3 ? h.split("").map((c) => c + c).join("") : h.padEnd(6, "0").slice(0, 6);
  return [parseInt(n.slice(0, 2), 16), parseInt(n.slice(2, 4), 16), parseInt(n.slice(4, 6), 16)];
}

function lin(c: number) {
  const s = c / 255;
  return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
}

export function luminance(hex: string) {
  const [r, g, b] = hexToRgb(hex);
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

/** Text colour that stays readable on the given background. */
export function inkOn(hex: string) {
  return luminance(hex) > 0.38 ? "#111111" : "#ffffff";
}

export type Swatch = { hex: string; weight?: number; label?: string };

/** Normalise weights to percentages that sum to 100, biggest first. */
export function ratios(swatches: Swatch[]): (Swatch & { pct: number })[] {
  const list = swatches.filter((s) => /^#?[0-9a-f]{3,6}$/i.test(s.hex.replace("#", "")));
  if (!list.length) return [{ hex: "#1a1a1a", pct: 100 }];
  const total = list.reduce((a, s) => a + (s.weight ?? 1), 0) || 1;
  const out = list
    .map((s) => ({ ...s, hex: s.hex.startsWith("#") ? s.hex : `#${s.hex}`, pct: ((s.weight ?? 1) / total) * 100 }))
    .sort((a, b) => b.pct - a.pct);
  return out;
}
