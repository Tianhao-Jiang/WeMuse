import type { ReactElement, ReactNode } from 'react'

export type FlatShape = {
  body: string
  details: ReactElement
  seams?: ReactElement
  folds?: string
  back?: string
}

export function Pair({ children }: { children: ReactNode }) {
  return <>{children}<g transform="translate(200) scale(-1 1)">{children}</g></>
}

export function Buttons({ x = 100, rows, radius = 1.65 }: {
  x?: number
  rows: readonly number[]
  radius?: number
}) {
  return (
    <g fill="currentColor" fillOpacity=".23">
      {rows.map((y) => <circle key={y} cx={x} cy={y} r={radius} />)}
    </g>
  )
}

export function Panel({ d, light = false }: { d: string; light?: boolean }) {
  return <path d={d} fill={light ? '#fff' : '#000'} fillOpacity={light ? .13 : .095} />
}
