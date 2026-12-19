// Each pair is an editorial comparison. Other visible differences are not controlled.
export type Example = {
  photo: string;
  // Styling anchors from the outfit engine, not identified products in the photo.
  anchors: string[];
  label: string;
  alt: string;
  observation: string;
  experiment: string;
};
type Lesson = {
  id: string;
  topic: string;
  question: string;
  prompt: string;
  examples: [Example, Example];
};

export const lessons: Lesson[] = [
  {
    id: "length", topic: "比例", question: "你更喜欢哪种衣长？",
    prompt: "从衣摆看到鞋面，点一套看看比例。",
    examples: [
      {
        photo: "06", label: "短夹克", anchors: ["outer_18"],
        alt: "灰色短夹克配深灰阔腿裤和浅色鞋",
        observation: "夹克在裤腰附近收住，从衣摆到鞋面的裤线几乎没有遮挡。宽裤腿也显得利落。",
        experiment: "穿一条常穿的长裤，把上衣前摆塞进去一小截，再放下来。照镜子看看，哪一次先注意到裤腿？",
      },
      {
        photo: "03", label: "长大衣", anchors: ["outer_02"],
        alt: "驼色长大衣敞开，露出浅色内搭和长裤",
        observation: "大衣盖住了部分裤腿，两道敞开的门襟却把浅色内搭和长裤连成一条竖线。",
        experiment: "用一件长衬衫或开衫试试。先扣好，再敞开，看看中间露出的那道竖线有多宽。",
      },
    ],
  },
  {
    id: "contrast", topic: "配色", question: "第一眼，你看向哪里？",
    prompt: "先眯起眼睛看明暗，再选更喜欢的一套。",
    examples: [
      {
        photo: "01", label: "黑白对比", anchors: ["outer_01", "top_05"],
        alt: "黑大衣和黑长裤之间露出一块白衬衫",
        observation: "白衬衫夹在深色衣襟之间，明暗反差集中在上半身。裤子和鞋的颜色接近，视线在脚下停得短。",
        experiment: "在深色外套里换上白色内搭，拉上或敞开外套。只改变白色露出的面积，看看目光跟着怎么走。",
      },
      {
        photo: "03", label: "相近暖色", anchors: ["outer_02", "top_26"],
        alt: "驼色大衣、米白内搭和浅色裤子",
        observation: "驼色和米白之间的反差较轻，视线容易沿着整件大衣移动。袖口和衣摆的线条就更清楚了。",
        experiment: "挑两件深浅接近的衣服上下搭配，再只换一件反差大的内搭。看腰间的分界线在什么时候最明显。",
      },
    ],
  },
  {
    id: "surface", topic: "质感", question: "衣服上的光，怎么看？",
    prompt: "留意肩膀和手肘，看看光落在衣服上的样子。",
    examples: [
      {
        photo: "04", label: "柔和哑光", anchors: ["outer_21"],
        alt: "棕色哑光外套内搭细横条纹上衣",
        observation: "棕色外套的明暗过渡很轻。打开前襟，细横纹露出一小块，眼睛就有了停留的地方。",
        experiment: "把一件有图案的上衣穿在哑光外套里，慢慢合上衣襟，找出你觉得图案刚刚好的位置。",
      },
      {
        photo: "05", label: "清晰反光", anchors: ["outer_14"],
        alt: "黑色皮夹克的衣袖有亮光，内搭灰色连帽衫",
        observation: "袖子折起的地方有几道亮线，肩臂的轮廓很清楚。灰色内搭反光较弱，衬出了外套的光泽。",
        experiment: "把两件深色衣服放到窗边，转动袖子。选亮线更明显的一件做外层，再调换顺序比一比。",
      },
    ],
  },
  {
    id: "layers", topic: "层次", question: "裙子外面，加哪一层？",
    prompt: "从肩头看到裙摆，找一找直线和曲线。",
    examples: [
      {
        photo: "07", label: "挺括西装", anchors: ["outer_25", "bottom_12"],
        alt: "深色西装外套搭白衬衫和百褶裙",
        observation: "平直的肩线和西装下摆把上半身框住，下面的裙褶就显得更轻、更有动感。",
        experiment: "在裙子外加一件有领衬衫，扣上中间一颗扣子再解开，观察腰部和裙褶露出了多少。",
      },
      {
        photo: "02", label: "柔软开衫", anchors: ["outer_24", "bottom_15"],
        alt: "深灰开衫松松披在浅色垂坠长裙外",
        observation: "开衫沿手臂向下垂，和裙子的斜褶连在一起。领口和肩头的留白让深色外层看起来轻了一些。",
        experiment: "把开衫先穿好，再松松披在肩上。观察领口露出的形状，选一个活动起来也舒服的位置。",
      },
    ],
  },
];

export function readNote(lesson: Lesson): Example | undefined {
  try {
    const photo = localStorage.getItem("wemuse.practice." + lesson.id);
    return lesson.examples.find(example => example.photo === photo);
  } catch {
    return undefined;
  }
}

export function writeNote(lesson: Lesson, example?: Example) {
  const key = "wemuse.practice." + lesson.id;
  if (example) localStorage.setItem(key, example.photo);
  else localStorage.removeItem(key);
}
