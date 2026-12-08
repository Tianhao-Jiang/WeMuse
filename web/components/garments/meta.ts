import type { GarmentCategory, Shape } from './types'

type Box = [number, number, number, number]
type ShapeMeta = {
  category: GarmentCategory
  label: string
  box: Box
}

// Measure the stroked silhouettes, including both shoes and excluding the shadow.
function geometry(category: GarmentCategory, label: string, [left, top, right, bottom]: Box) {
  const width = Math.ceil(right - left)
  const height = Math.ceil(bottom - top)
  const box: Box = [(200 - width) / 2, (200 - height) / 2, width, height]
  const dx = 100 - (left + right) / 2
  const dy = 100 - (top + bottom) / 2
  return {
    meta: { category, label, box },
    transform: `translate(${dx.toFixed(2)} ${dy.toFixed(2)})`,
  }
}

const shapeGeometry = {
  coat_long: geometry('outer', '双排扣长大衣', [23.35, 11.35, 176.65, 190.22]),
  trench: geometry('outer', '束腰风衣', [23.35, 11.35, 176.65, 190.65]),
  blazer: geometry('outer', '平驳领西装', [18.35, 18.35, 181.65, 181.65]),
  bomber: geometry('outer', '飞行夹克', [15.35, 21.91, 184.65, 179.65]),
  leather_jacket: geometry('outer', '机车皮衣', [16.35, 21.35, 183.65, 177.65]),
  puffer: geometry('outer', '绗缝羽绒服', [11.25, 14.35, 188.75, 183.15]),
  denim_jacket: geometry('outer', '牛仔夹克', [14.35, 21.35, 185.65, 177.65]),
  cardigan: geometry('outer', 'V 领开衫', [15.35, 26.35, 184.65, 177.65]),
  shacket: geometry('outer', '衬衫式外套', [13.35, 19.35, 186.65, 178.49]),
  tee: geometry('top', '圆领 T 恤', [16.35, 25.35, 183.65, 176.15]),
  shirt: geometry('top', '尖领衬衫', [16.35, 23.35, 183.65, 175.36]),
  knit_sweater: geometry('top', '麻花毛衣', [15.35, 23.35, 184.65, 177.65]),
  turtleneck: geometry('top', '翻折高领衫', [18.35, 23.35, 181.65, 176.65]),
  camisole: geometry('top', '细肩带上衣', [54.35, 24.35, 145.65, 177.15]),
  hoodie: geometry('top', '连帽卫衣', [15.35, 20.35, 184.65, 179.15]),
  blouse: geometry('top', '泡袖女衫', [17.04, 24.35, 182.96, 177.1]),
  polo: geometry('top', 'Polo 衫', [17.35, 25.35, 182.65, 177.65]),
  wide_trousers: geometry('bottom', '阔腿西裤', [39.35, 7.35, 160.65, 194.1]),
  straight_jeans: geometry('bottom', '直筒牛仔裤', [55.35, 7.35, 144.65, 193.65]),
  slim_trousers: geometry('bottom', '修身西裤', [56.35, 7.35, 143.65, 193.65]),
  pleated_skirt: geometry('bottom', '百褶半裙', [31.35, 28.35, 168.65, 174.32]),
  slip_skirt: geometry('bottom', '斜裁半裙', [30.35, 26.35, 169.65, 174.65]),
  cargo_pants: geometry('bottom', '工装长裤', [49.35, 7.35, 150.65, 193.65]),
  shorts: geometry('bottom', '翻边短裤', [32.35, 41.35, 167.65, 159.98]),
  mini_skirt: geometry('bottom', 'A 字短裙', [37.35, 36.35, 162.65, 164.65]),
  slip_dress: geometry('onepiece', '斜裁吊带裙', [44.35, 7.35, 155.65, 192.99]),
  shirt_dress: geometry('onepiece', '束腰衬衫裙', [25.35, 10.35, 174.65, 190.47]),
  knit_dress: geometry('onepiece', '高领针织裙', [25.35, 10.35, 174.65, 190.22]),
  loafers: geometry('shoes', '鞍带乐福鞋', [15.91, 60.2, 181.65, 146.65]),
  sneakers: geometry('shoes', '低帮运动鞋', [18.35, 53.75, 184.65, 144.65]),
  chunky_sneakers: geometry('shoes', '厚底运动鞋', [19.35, 48.56, 188.05, 152.65]),
  ankle_boots: geometry('shoes', '切尔西短靴', [18.57, 34.35, 182.65, 153.65]),
  tall_boots: geometry('shoes', '长筒靴', [19.57, 15.77, 184.65, 178.65]),
  pumps: geometry('shoes', '尖头高跟鞋', [21.22, 55.02, 181.92, 145.65]),
  mary_janes: geometry('shoes', '玛丽珍鞋', [16.02, 60.35, 181.72, 151.65]),
  derby: geometry('shoes', '德比鞋', [16.02, 60.35, 183.09, 151.65]),
} satisfies Record<Shape, ReturnType<typeof geometry>>

export const SHAPE_META = Object.fromEntries(
  Object.entries(shapeGeometry).map(([shape, { meta }]) => [shape, meta]),
) as Record<Shape, ShapeMeta>

export function getShapeTransform(shape: Shape) {
  return shapeGeometry[shape].transform
}
