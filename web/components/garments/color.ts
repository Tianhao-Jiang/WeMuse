type Hsl = [hue: number, saturation: number, lightness: number]

const clamp = (channel: number) => Math.max(0, Math.min(1, channel))

function hexToRgb(hex: string): [number, number, number] {
  const value = hex.trim().replace(/^#/, '')
  const expanded = value.length === 3 ? value.replace(/./g, '$&$&') : value
  const rgb = /^[\da-f]{6}$/i.test(expanded) ? Number.parseInt(expanded, 16) : 0x77716a
  return [(rgb >> 16) / 255, ((rgb >> 8) & 255) / 255, (rgb & 255) / 255]
}

export function hexToHsl(hex: string): Hsl {
  const [r, g, b] = hexToRgb(hex)
  const min = Math.min(r, g, b)
  const max = Math.max(r, g, b)
  const chroma = max - min
  const lightness = (max + min) / 2
  if (chroma === 0) return [0, 0, lightness]

  let hue: number
  if (max === r) hue = (g - b) / chroma
  else if (max === g) hue = (b - r) / chroma + 2
  else hue = (r - g) / chroma + 4

  const saturation = chroma / (1 - Math.abs(2 * lightness - 1))
  return [((hue + 6) % 6) * 60, saturation, lightness]
}

export function hslToHex([hue, saturation, lightness]: Hsl): string {
  const h = ((hue % 360) + 360) % 360 / 360
  const s = clamp(saturation)
  const l = clamp(lightness)
  const amplitude = s * Math.min(l, 1 - l)
  const channel = (offset: number) => {
    const k = (offset + h * 12) % 12
    const value = l - amplitude * Math.max(-1, Math.min(k - 3, 9 - k, 1))
    return Math.round(value * 255).toString(16).padStart(2, '0')
  }
  return `#${channel(0)}${channel(8)}${channel(4)}`
}

export function darken(hex: string, amount: number): string {
  const [hue, saturation, lightness] = hexToHsl(hex)
  return hslToHex([hue, saturation, lightness * (1 - clamp(amount))])
}

export function lighten(hex: string, amount: number): string {
  const [hue, saturation, lightness] = hexToHsl(hex)
  return hslToHex([hue, saturation, lightness + (1 - lightness) * clamp(amount)])
}

export function isLight(hex: string): boolean {
  const [r, g, b] = hexToRgb(hex).map((channel) =>
    channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4,
  )
  return 0.2126 * r + 0.7152 * g + 0.0722 * b >= 0.24
}
