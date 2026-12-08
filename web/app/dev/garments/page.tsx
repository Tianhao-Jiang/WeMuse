import {
  Garment, SHAPE_META, type GarmentCategory, type GarmentPattern, type Shape, type Texture,
} from '@/components/garments'

const samples = {
  coat_long: ['wool', '#89715d'],
  trench: ['cotton', '#c0a279'],
  blazer: ['tweed', '#746c65'],
  bomber: ['nylon', '#666f51'],
  leather_jacket: ['leather', '#423433'],
  puffer: ['nylon', '#6d8091'],
  denim_jacket: ['denim', '#546f91'],
  cardigan: ['knit', '#955c58'],
  shacket: ['corduroy', '#8b6b4c'],
  tee: ['jersey', '#eee7d9'],
  shirt: ['cotton', '#c5d2df'],
  knit_sweater: ['knit', '#c9b6a5'],
  turtleneck: ['knit', '#626469'],
  camisole: ['satin', '#a47683'],
  hoodie: ['jersey', '#9b9c99'],
  blouse: ['sheer', '#b289a2'],
  polo: ['cotton', '#647d70'],
  wide_trousers: ['wool', '#79736e'],
  straight_jeans: ['denim', '#385878'],
  slim_trousers: ['wool', '#4e4e59'],
  pleated_skirt: ['wool', '#896263'],
  slip_skirt: ['satin', '#7f8c66'],
  cargo_pants: ['cotton', '#838369'],
  shorts: ['linen', '#c7af8f'],
  mini_skirt: ['tweed', '#a19c8e'],
  slip_dress: ['satin', '#995766'],
  shirt_dress: ['linen', '#a5ab96'],
  knit_dress: ['knit', '#6f666d'],
  loafers: ['leather', '#673e39'],
  sneakers: ['cotton', '#7d8793'],
  chunky_sneakers: ['nylon', '#9c9e91'],
  ankle_boots: ['leather', '#483e38'],
  tall_boots: ['suede', '#795b4b'],
  pumps: ['leather', '#8e3b40'],
  mary_janes: ['leather', '#5e4259'],
  derby: ['leather', '#4c5053'],
} satisfies Record<Shape, [Texture, string]>

const categories: Record<GarmentCategory, string> = {
  outer: '外套', top: '上装', bottom: '下装', onepiece: '连衣裙', shoes: '鞋履',
}

const textures: Record<Texture, string> = {
  wool: '羊毛呢', knit: '针织', satin: '缎面', denim: '牛仔布', leather: '皮革',
  cotton: '棉布', linen: '亚麻', nylon: '尼龙', tweed: '粗花呢',
  corduroy: '灯芯绒', sheer: '透纱', suede: '麂皮绒', jersey: '汗布',
}

const patterns: Record<Exclude<GarmentPattern, 'solid'>, string> = {
  stripe: '海魂条纹', check: '格纹', print: '几何碎花',
}

const thumbnailShapes: Shape[] = [
  'coat_long', 'trench', 'knit_sweater', 'hoodie',
  'wide_trousers', 'straight_jeans', 'slim_trousers', 'cargo_pants', 'pleated_skirt',
  'slip_dress', 'shirt_dress', 'knit_dress',
  'loafers', 'mary_janes', 'derby', 'pumps', 'ankle_boots',
]

const imageClass = 'block aspect-square w-full bg-card/60 p-2 sm:p-3'
const gridClass = 'grid grid-cols-2 gap-x-3 gap-y-6 sm:grid-cols-4 lg:grid-cols-6'
const sectionClass = 'space-y-4 border-t border-hair pt-4'
const headingClass = 'cn-title text-lg text-ink'

function Caption({ name, code, dimensions }: { name: string; code: string; dimensions?: string }) {
  return <figcaption className="space-y-0.5 px-0.5 pt-2 leading-tight">
    <div className="text-sm text-ink">{name}</div>
    <div className="flex flex-wrap gap-x-2 font-mono text-[10px] text-graphite">
      <span className="break-all">{code}</span>
      {dimensions && <span className="whitespace-nowrap">{dimensions}</span>}
    </div>
  </figcaption>
}

export default function GarmentsPage() {
  const shapes = Object.keys(samples) as Shape[]

  return (
    <main className="min-h-dvh bg-paper px-4 py-9 text-ink sm:px-8 sm:py-14">
      <div className="mx-auto max-w-6xl space-y-10">
        <header className="space-y-2">
          <h1 className="cn-title text-3xl sm:text-4xl">单品平铺图</h1>
          <p className="text-sm text-graphite">36 个版型 · 13 种面料 · 3 种图案</p>
        </header>

        {(Object.keys(categories) as GarmentCategory[]).map((category) => (
          <section key={category} className={sectionClass} aria-labelledby={category}>
            <h2 id={category} className={headingClass}>{categories[category]}</h2>
            <div className={gridClass}>
              {shapes.filter((shape) => SHAPE_META[shape].category === category).map((shape) => {
                const [texture, color] = samples[shape]
                const { label, box: [, , width, height] } = SHAPE_META[shape]
                return <figure key={shape}>
                  <Garment shape={shape} texture={texture} color={color} className={imageClass} />
                  <Caption name={label} code={shape} dimensions={`${width} × ${height}`} />
                </figure>
              })}
            </div>
          </section>
        ))}

        <section className={sectionClass} aria-labelledby="textures">
          <h2 id="textures" className={headingClass}>面料对照</h2>
          <div className={gridClass}>
            {(Object.keys(textures) as Texture[]).map((texture) => (
              <figure key={texture}>
                <Garment shape="tee" texture={texture} color="#8c747e" title={textures[texture]}
                  className={imageClass} />
                <Caption name={textures[texture]} code={texture} />
              </figure>
            ))}
          </div>
        </section>

        <section className={sectionClass} aria-labelledby="patterns">
          <h2 id="patterns" className={headingClass}>图案对照</h2>
          <div className={gridClass}>
            {(Object.keys(patterns) as (keyof typeof patterns)[]).map((pattern) => (
              <figure key={pattern}>
                <Garment shape="tee" texture="cotton" color="#d4c9b6" pattern={pattern}
                  title={patterns[pattern]} className={imageClass} />
                <Caption name={patterns[pattern]} code={pattern} />
              </figure>
            ))}
          </div>
        </section>

        <section className={sectionClass} aria-labelledby="thumbnails">
          <h2 id="thumbnails" className={headingClass}>32px 缩略图</h2>
          <div className="flex flex-wrap gap-2">
            {thumbnailShapes.map((shape) => {
              const [texture, color] = samples[shape]
              return <Garment key={shape} shape={shape} texture={texture} color={color}
                detail="simple" shadow={false} className="size-8 bg-card/60" />
            })}
          </div>
        </section>
      </div>
    </main>
  )
}
