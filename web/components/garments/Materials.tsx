import type { GarmentPattern, Texture } from './types'

type FabricProps = {
  texture: Texture
  id: string
  effectId: string
  edgeId: string
  ink: string
  lightInk: boolean
}

export function Fabric({ texture, id, effectId, edgeId, ink, lightInk }: FabricProps) {
  switch (texture) {
    case 'wool':
    case 'suede':
      return <>
        <filter id={effectId} x="0%" y="0%" width="100%" height="100%"
          colorInterpolationFilters="sRGB">
          <feTurbulence type="fractalNoise" baseFrequency={texture === 'wool' ? '.82' : '.48 .73'}
            numOctaves={texture === 'wool' ? 3 : 2} stitchTiles="stitch" seed={12} />
          <feColorMatrix type="matrix" values={lightInk
            ? '0 0 0 0 .98  0 0 0 0 .94  0 0 0 0 .86  .95 0 0 0 -.36'
            : '0 0 0 0 .14  0 0 0 0 .11  0 0 0 0 .09  .95 0 0 0 -.36'} />
        </filter>
        <pattern id={id} width="50" height="50" patternUnits="userSpaceOnUse">
          <rect width="50" height="50" filter={`url(#${effectId})`}
            opacity={texture === 'wool' ? '.45' : '.64'} />
        </pattern>
      </>
    case 'knit':
      return <pattern id={id} width="4" height="7" patternUnits="userSpaceOnUse">
        <path d="M1 0v7" stroke="#fff" strokeOpacity=".18" strokeWidth=".72" />
        <path d="M2.8 0v7" stroke="#000" strokeOpacity=".2" strokeWidth=".64" />
        <path d="M.7 1.5l1.1 1.4-.9 1.4m0 .6 1 1.4" fill="none" stroke={ink}
          strokeOpacity=".21" strokeWidth=".42" />
      </pattern>
    case 'satin':
      return <>
        <linearGradient id={effectId} x1="0%" y1="80%" x2="100%" y2="25%">
          <stop stopColor="#080507" stopOpacity=".22" />
          <stop offset=".31" stopColor="#080507" stopOpacity="0" />
          <stop offset=".39" stopColor="#fff" stopOpacity="0" />
          <stop offset=".54" stopColor="#fff9f0" stopOpacity=".5" />
          <stop offset=".62" stopColor="#fff" stopOpacity=".05" />
          <stop offset=".68" stopColor="#301626" stopOpacity=".18" />
          <stop offset=".88" stopColor="#301626" stopOpacity="0" />
        </linearGradient>
        <pattern id={id} width="200" height="200" patternUnits="userSpaceOnUse">
          <rect width="200" height="200" fill={`url(#${effectId})`} />
        </pattern>
      </>
    case 'denim':
      return <pattern id={id} width="4" height="4" patternUnits="userSpaceOnUse">
        <path d="M-1 2 2-1M-1 6 6-1M3 6 6 3" stroke="#e8e6df"
          strokeOpacity=".2" strokeWidth=".7" />
        <path d="M-1 4 4-1M1 6 6 1" stroke="#171a27" strokeOpacity=".24" strokeWidth=".55" />
      </pattern>
    case 'leather':
      return <>
        <linearGradient id={effectId} x1="4%" y1="12%" x2="100%" y2="68%">
          <stop stopColor="#000" stopOpacity=".2" />
          <stop offset=".25" stopColor="#fff" stopOpacity=".02" />
          <stop offset=".34" stopColor="#fff6ef" stopOpacity=".34" />
          <stop offset=".49" stopColor="#fff" stopOpacity=".04" />
          <stop offset=".59" stopColor="#13101b" stopOpacity=".29" />
          <stop offset=".76" stopColor="#fff" stopOpacity=".11" />
          <stop offset="1" stopColor="#000" stopOpacity=".25" />
        </linearGradient>
        <linearGradient id={edgeId}>
          <stop stopColor="#000" stopOpacity=".34" />
          <stop offset=".22" stopColor="#000" stopOpacity="0" />
          <stop offset=".76" stopColor="#000" stopOpacity="0" />
          <stop offset="1" stopColor="#000" stopOpacity=".4" />
        </linearGradient>
        <pattern id={id} width="200" height="200" patternUnits="userSpaceOnUse">
          <rect width="200" height="200" fill={`url(#${effectId})`} />
          <rect width="200" height="200" fill={`url(#${edgeId})`} />
        </pattern>
      </>
    case 'cotton':
      return <pattern id={id} width="8" height="9" patternUnits="userSpaceOnUse">
        <path d="M1 2h3m1 5h2M2 5h1" stroke={ink} strokeOpacity=".075" strokeWidth=".45" />
      </pattern>
    case 'linen':
      return <pattern id={id} width="17" height="15" patternUnits="userSpaceOnUse">
        <path d="M1 0v7m8-4v10m6-7v8M0 3h6m3 0h7M2 9h6m2 2h7"
          stroke="#fff" strokeWidth=".48" strokeOpacity=".25" />
        <path d="M4 0v6l.25 4L4 15M13 0v3m0 7v5M0 6h9l6 .2M2 13h12" fill="none"
          stroke={ink} strokeWidth=".36" strokeOpacity=".23" />
        <path d="M4 5v4m9 3v2M2 6h3m7 7h4" stroke={ink} strokeWidth=".85" strokeOpacity=".27" />
        <path d="M1 1v5m8 5v3M7 3h4m-9 6h5" stroke="#fff" strokeWidth=".95" strokeOpacity=".28" />
      </pattern>
    case 'nylon':
      return <>
        <linearGradient id={effectId} x1="5%" y1="5%" x2="95%" y2="82%">
          <stop stopColor="#fff" stopOpacity=".02" />
          <stop offset=".3" stopColor="#fff" stopOpacity=".27" />
          <stop offset=".57" stopColor="#fff" stopOpacity=".04" />
          <stop offset=".78" stopColor="#223348" stopOpacity=".18" />
          <stop offset="1" stopColor="#fff" stopOpacity=".1" />
        </linearGradient>
        <pattern id={id} width="200" height="200" patternUnits="userSpaceOnUse">
          <rect width="200" height="200" fill={`url(#${effectId})`} />
        </pattern>
      </>
    case 'tweed':
      return <pattern id={id} width="19" height="16" patternUnits="userSpaceOnUse">
        <path d="M0 .6h19M0 5.8h19M0 10.3h19M1 0v16m5-16v16m4-16v16m5-16v16"
          stroke="#eee2cc" strokeWidth=".5" strokeOpacity=".22" />
        <path d="M2 2h2.8m3 5h2.4m3.6-3.8h1.8m.4 8h2M1 10h2m2.2 4h2.4m4.4.4h2.3M9 10h2"
          stroke="#c49872" strokeWidth="1.25" strokeOpacity=".49" />
        <path d="M5 1h2m-3 5h1m4-3h1.6m5.4 3.5h2.5m-8 6.5h1.6m-7.7-2h1.2m-5.9-7.5v2m5.7 2.3v2m10.3 3.4v1.6"
          stroke="#2b2630" strokeWidth="1.1" strokeOpacity=".42" />
        <path d="M3 3v1m2 4h2M9 1v1m8 0v.7m-5 2.2h2m-3 3.6h1.6M2 14h1.2m5 .5v1m5-5v1"
          stroke="#f5e5cc" strokeWidth="1" strokeOpacity=".44" />
      </pattern>
    case 'corduroy':
      return <pattern id={id} width="5" height="6" patternUnits="userSpaceOnUse">
        <path d="M.8 0v6" stroke="#1f1812" strokeWidth="1.35" strokeOpacity=".36" />
        <path d="M2.7 0v6" stroke="#f7e7d4" strokeWidth="1.2" strokeOpacity=".24" />
        <path d="M3.4 1v1.5m0 1v1.5" stroke="#f7e7d4" strokeWidth=".5" strokeOpacity=".17" />
      </pattern>
    case 'sheer':
      return <pattern id={id} width="3" height="3" patternUnits="userSpaceOnUse">
        <path d="M-1 1 1-1m-2 5 5-5M2 4l2-2M-1 2l2 2m-2-5 5 5M2-1l2 2"
          stroke={ink} strokeWidth=".36" strokeOpacity=".36" />
      </pattern>
    case 'jersey':
      return <pattern id={id} width="5" height="6" patternUnits="userSpaceOnUse">
        <path d="M1 1q0 1.5 1 2 1-.5 1-2m0 3q0 1 1 2" fill="none"
          stroke={ink} strokeWidth=".52" strokeOpacity=".085" />
      </pattern>
  }
}

export function Motif({ pattern, id, ink }: {
  pattern: Exclude<GarmentPattern, 'solid'>
  id: string
  ink: string
}) {
  switch (pattern) {
    case 'stripe':
      return <pattern id={id} width="200" height="13" patternUnits="userSpaceOnUse">
        <rect width="200" height="4.25" fill={ink} opacity=".59" />
        <path d="M0 5.25h200" stroke={ink} strokeWidth=".42" opacity=".28" />
      </pattern>
    case 'check':
      return <pattern id={id} width="22" height="22" patternUnits="userSpaceOnUse">
        <path d="M4 0v22M0 4h22" stroke={ink} strokeWidth="5" strokeOpacity=".27" />
        <path d="M9 0v22M0 9h22m8-9v22M0 17h22" stroke={ink} strokeWidth=".56" strokeOpacity=".31" />
        <path d="M12 0v22M0 12h22" stroke="#fff" strokeWidth=".72" strokeOpacity=".42" />
      </pattern>
    case 'print':
      return <pattern id={id} width="26" height="22" patternUnits="userSpaceOnUse">
        <path d="M6 13q-4-1-3-4 3 0 4 3 0-4 3-4 2 3-2 5 4-1 4 2-3 2-5-1l-1 3-1-.5Z
          M19 7q-4-1-3-3 2-1 3 2 0-4 3-3 1 2-2 4 4-1 4 2-3 1-4-1l-1 2-1-.5Z"
          fill={ink} opacity=".66" />
        <path d="M16 16l2-1 1 2-2 1ZM4 3l1.5-1L7 4 5 5ZM23 19l1-2 1.5 1.5-1 1.5Z"
          fill="#d6ad72" opacity=".8" />
        <circle cx="7.2" cy="13.2" r="1" fill="#f4e4bc" />
        <circle cx="19.7" cy="7.4" r=".8" fill="#f4e4bc" />
      </pattern>
  }
}
