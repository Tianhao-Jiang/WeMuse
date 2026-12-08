import { useId, type JSX } from 'react'
import { darken, isLight, lighten } from './color'
import { Fabric, Motif } from './Materials'
import { getShapeTransform, SHAPE_META } from './meta'
import { bottoms } from './shapes/bottoms'
import { onepiece } from './shapes/onepiece'
import { outer } from './shapes/outer'
import { shoes } from './shapes/shoes'
import { tops } from './shapes/tops'
import type { FlatShape } from './shapes/shared'
import type { GarmentPattern, Shape, Texture } from './types'

export type GarmentProps = {
  shape: Shape
  texture: Texture
  color: string
  pattern?: GarmentPattern
  className?: string
  title?: string
  shadow?: boolean
  detail?: 'full' | 'simple'
}

const shapes: Record<Shape, FlatShape> = { ...outer, ...tops, ...bottoms, ...onepiece, ...shoes }

function Cable() {
  return <g strokeWidth=".8" opacity=".44" fill="none">
    {[66, 83, 100, 117, 134].map((y) => (
      <g key={y} transform={`translate(100 ${y})`}>
        <path d="M-3-1C-7 4-6 8-1 11q4 3 4 6M3-1q0 4-4 7m-2 2q-5 4 0 9M3 1q5 6 0 10" />
        <path d="M-7 0v16M7 0v16" strokeWidth=".45" />
      </g>
    ))}
  </g>
}

export function Garment({
  shape, texture, color, pattern = 'solid', className, title, shadow = true, detail = 'full',
}: GarmentProps): JSX.Element {
  const id = `garment-${useId().replace(/:/g, '')}`
  const bodyId = `${id}-body`
  const clipId = `${id}-clip`
  const volumeId = `${id}-volume`
  const fabricId = `${id}-fabric`
  const motifId = `${id}-motif`
  const shadowId = `${id}-shadow`
  const full = detail === 'full'
  const { body, details, seams, folds, back } = shapes[shape]
  const label = title ?? SHAPE_META[shape].label
  const lightBase = isLight(color)
  const outline = darken(color, .38)
  const ink = lightBase ? darken(color, .68) : lighten(color, .64)
  const motifInk = lightBase ? darken(color, .82) : lighten(color, .68)

  function paint(fill: string, transform?: string) {
    return <g transform={transform}>
      <use href={`#${bodyId}`} fill={fill} fillOpacity={texture === 'sheer' ? .55 : 1} />
      <g clipPath={`url(#${clipId})`}>
        {full && <>
          <rect width="200" height="200" fill={`url(#${fabricId})`} />
          {pattern !== 'solid' && <rect width="200" height="200" fill={`url(#${motifId})`} />}
          <rect width="200" height="200" fill={`url(#${volumeId})`}
            opacity={texture === 'sheer' ? .58 : 1} />
          {folds && <>
            <path d={folds} fill="none" stroke="#16121a" strokeWidth="2" opacity=".13" />
            <path d={folds} fill="none" stroke="#fffaf4" strokeWidth="1.18" opacity=".15"
              transform="translate(1 -.65)" />
          </>}
        </>}
        <g fill="none" color={ink} stroke={ink} strokeWidth={full ? .8 : 1.2}
          strokeOpacity={full ? .53 : .68}>
          {details}
          {full && texture === 'knit' && shape === 'knit_sweater' && <Cable />}
          {full && seams && (texture === 'denim'
            ? <g stroke="#C9A25B" strokeOpacity=".55" strokeDasharray="1.45 1.6">{seams}</g>
            : <g strokeOpacity=".4">{seams}</g>)}
        </g>
      </g>
      <use href={`#${bodyId}`} fill="none" stroke={outline} strokeWidth="1.3" />
    </g>
  }

  return (
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" className={className}
      role="img" aria-label={label} strokeLinejoin="round" strokeLinecap="round">
      <title>{label}</title>
      <defs>
        <path id={bodyId} d={body} />
        <clipPath id={clipId}><use href={`#${bodyId}`} /></clipPath>
        {full && <>
          <linearGradient id={volumeId} x1="0%" y1="0%" x2="100%" y2="100%">
            <stop stopColor="#fff" stopOpacity=".12" />
            <stop offset=".52" stopColor="#fff" stopOpacity="0" />
            <stop offset="1" stopColor="#000" stopOpacity=".1" />
          </linearGradient>
          <Fabric texture={texture} id={fabricId} effectId={`${id}-fabric-effect`}
            edgeId={`${id}-fabric-edge`} ink={ink} lightInk={!lightBase} />
          {pattern !== 'solid' && <Motif pattern={pattern} id={motifId} ink={motifInk} />}
        </>}
        {shadow && <filter id={shadowId} x="-20%" y="-30%" width="140%" height="165%"
          colorInterpolationFilters="sRGB">
          <feDropShadow dx="0" dy="3" stdDeviation="3.5" floodColor="#211b15" floodOpacity=".16" />
        </filter>}
      </defs>
      <g transform={getShapeTransform(shape)} filter={shadow ? `url(#${shadowId})` : undefined}>
        {back && paint(darken(color, lightBase ? .14 : .22), back)}
        {paint(color)}
      </g>
    </svg>
  )
}
