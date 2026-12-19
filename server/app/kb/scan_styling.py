"""Editorial pairings around the selected garment. No merchant data or model call."""

from app.catalog import ITEMS
from app.kb.shopping import Features


def piece(key: str) -> dict[str, str]:
    item = ITEMS[key]
    return {"name": item.name, "hex": item.color.hex}


def look(title: str, keys: str, reason: str, alternate: str, compare: str) -> dict:
    return {
        "title": title,
        "pieces": [piece(k) for k in keys.split()],
        "reason": reason,
        "swap": piece(alternate),
        "compare": compare,
    }


def pairings(body: Features) -> list[dict]:
    details = set(body.details)
    shape = body.subcategory
    dark = body.color in {"黑色", "藏蓝色", "棕色", "酒红色"}
    if body.category == "outer":
        if shape in {"leather_jacket", "denim_jacket", "bomber"}:
            return [
                look(
                    "复古街头",
                    "top_01 bottom_07 shoes_13",
                    "白短袖在领口露一小圈，厚底靴和夹克上下呼应。",
                    "shoes_04",
                    "白鞋接住领口的白，脚下变轻。试着把裤脚卷到刚好露出鞋口。",
                ),
                look(
                    "柔和反差",
                    "top_15 bottom_15 shoes_11",
                    "细针织贴近身体，让缎裙从夹克下面垂下来。走动时看两种面料一硬一软。",
                    "shoes_18",
                    "银鞋把裙摆的光泽延伸到脚背，黑靴则把裙摆的边界画得更清楚。",
                ),
            ]
        if shape in {"shell", "puffer"}:
            return [
                look(
                    "城市户外",
                    "top_15 bottom_19 shoes_14",
                    "收紧裤口，给外套的体积留出空间。",
                    "shoes_06",
                    "跑鞋露出脚踝，看看腿部轮廓在哪儿收住。",
                ),
                look(
                    "日常层次",
                    "top_26 bottom_07 shoes_04",
                    "把浅色留在领口和鞋面，直筒裤顺着腿落下来。",
                    "shoes_12",
                    "深色短靴与裤脚连成一段，视线更容易停在领口。",
                ),
            ]
        return [
            look(
                "利落通勤",
                ("top_05" if dark else "top_14") + " bottom_02 shoes_01",
                "把内搭收进裤腰，外套敞开穿。裤子和鞋连成一条深色竖线。",
                "shoes_04",
                "白鞋在裤脚下画出一道亮边，整套更轻快。换回黑鞋，裤腿和鞋面连成一片，纵向线条更完整。",
            ),
            look(
                "周末散步",
                "top_12 bottom_06 shoes_04",
                "罗纹针织把领口衬得柔和，牛仔裤只在鞋面留一道浅褶。",
                "shoes_02",
                "棕色乐福鞋呼应燕麦色，把原本跳出来的白色收回暖色里。",
            ),
        ]
    if body.category == "top":
        if details & {"扭结", "打结", "收腰", "无袖"} or shape in {"tank", "camisole"}:
            return [
                look(
                    "轻盈日常",
                    ("bottom_04" if dark else "bottom_02") + " shoes_19",
                    "让上衣下摆自然盖住裤头。腰间少一条皮带，褶线和阔腿裤的垂线都更清楚。"
                    if details & {"扭结", "打结", "收腰"}
                    else "宽裤腿衬出肩臂的轻盈。把上衣前摆稍稍收进裤腰，侧面留松。",
                    "shoes_11",
                    "浅口鞋露出脚背，裤脚显得轻。换黑靴后，阔腿裤下多了一段深色，整套看起来上轻下重。",
                ),
                look(
                    "晚间微光",
                    "bottom_17 shoes_11",
                    "缎裙的微光会随步子移动。颈间留白，耳边只戴一对小耳钉，让上衣的剪裁更醒目。",
                    "shoes_18",
                    "银色浅口鞋多露出一截脚背，也把缎面的反光引到脚尖。",
                ),
            ]
        if shape == "tee" or details & {"水洗", "压字", "做旧水洗"}:
            return [
                look(
                    "简洁街头",
                    "bottom_02 shoes_04",
                    "只塞进前面一小段衣摆，露出西裤的两道褶。薄底白鞋让宽裤脚显得轻。",
                    "shoes_22",
                    "薄底白鞋让人先注意到裤脚。换深色德比鞋，鞋面和裤腿连在一起，视线更容易回到上衣。",
                ),
                look(
                    "复古工装",
                    "bottom_20 shoes_13",
                    "让上衣下摆刚好盖住裤头。裤侧口袋和厚底靴把分量留在下半身。",
                    "shoes_07",
                    "低帮绒面鞋缩小了鞋头的体积。对比裤脚，哪一版看起来更松快？",
                ),
            ]
        return [
            look(
                "日常通勤",
                "bottom_01 shoes_01",
                "前摆收进裤腰，侧边稍微放松。笔直的裤线把上半身的余量衬出来。",
                "shoes_20",
                "酒红鞋会把目光引向脚背。上衣颜色鲜艳时，换回黑鞋，看看视线是否更集中。",
            ),
            look(
                "周末出门",
                "bottom_06 shoes_04",
                "直筒牛仔裤配一双薄底鞋，裤脚落在鞋口。把袖口或衣摆整理出一道干净的边。",
                "shoes_12",
                "短靴盖住脚踝，裤脚与鞋口从分开变成相接，整体更利落。",
            ),
        ]
    if body.category == "bottom":
        skirt = "skirt" in shape
        return [
            look(
                "简洁通勤",
                ("top_05" if dark else "top_14") + " shoes_01",
                "把上衣收进腰头，给裙摆的摆动留空间。"
                if skirt
                else "露出裤腰，两侧裤线就能从腰头一直看到鞋面。",
                "shoes_19",
                "浅口鞋露出脚背，观察下摆和地面之间的留白。",
            ),
            look(
                "学院休闲",
                "top_01 outer_25 shoes_04",
                "白色内搭和鞋子隔着下装互相呼应，西装敞开，露出腰线。",
                "shoes_02",
                "棕色软皮鞋比白鞋暗，换上后白色内搭更显眼，视线也跟着上移。",
            ),
        ]
    if body.category == "onepiece":
        return [
            look(
                "松弛日常",
                "outer_24 shoes_04",
                "粗针开衫只扣上面一颗，下面留出倒 V，让裙子的线条从腰间展开。",
                "shoes_12",
                "棕色短靴给裙摆加了一点分量。对照白鞋，看看哪种更显轻盈。",
            ),
            look(
                "晚间出门",
                "outer_07 shoes_11",
                "单扣西装敞开穿，让裙子从领口到裙摆保持连续。",
                "shoes_18",
                "银色鞋面在深色外套下留一处反光，试试去掉其他亮饰。",
            ),
        ]
    if body.category == "shoes":
        return [
            look(
                "利落短线",
                "top_05 bottom_08",
                "衬衫下摆收进腰头，九分裤让鞋口完整露出来。",
                "bottom_07",
                "长裤多盖住一点鞋面。照镜子时看鞋头还露出多少。",
            ),
            look(
                "复古休闲",
                "top_01 outer_13 bottom_01",
                "用短夹克抬高腰线，直筒裤脚轻触鞋面。",
                "bottom_02",
                "裤口放宽，鞋子显得更小。哪一版更能看清鞋型？",
            ),
        ]
    return [
        look(
            "留白通勤",
            "top_05 bottom_02 shoes_01",
            "白衬衫和黑裤分出两块干净的底色，把配饰放在反差更明显的那一侧。",
            "shoes_20",
            "鞋面多了一点酒红，配饰有了第二个颜色与它呼应或争夺视线。",
        ),
        look(
            "柔和层次",
            "top_12 bottom_06 shoes_03",
            "用燕麦色针织和绒面鞋做柔和的背景，配饰的边缘更容易被看见。",
            "shoes_04",
            "白鞋让下半身亮起来。遮住鞋面，看看配饰的存在感怎么变。",
        ),
    ]


CUTS = {
    "outer": ("城市叠穿", "先看肩线，再看外套下摆与内搭的距离。两道边错开，层次就出来了。"),
    "coat_long": ("都市极简", "长衣摆把视线往下带。敞开穿时，两条门襟会在身前留出一道窄长的空间。"),
    "trench": (
        "英伦休闲",
        "风衣的领口和腰带分别画出斜线与横线。把腰带系到身后，前身就多了两条竖线。",
    ),
    "blazer": (
        "现代西装",
        "扣上一粒扣子，看看驳领的两条斜线在哪里相交。交点越高，腰线看起来也越高。",
    ),
    "leather_jacket": (
        "复古机车",
        "皮面的亮处会勾出肩膀和手肘的轮廓。里面换一件哑光的薄内搭，外套的边缘会更清楚。",
    ),
    "denim_jacket": (
        "复古工装",
        "看门襟和肩缝的车线。它们把衣身分成几块，内搭越简单，分割线越清楚。",
    ),
    "top": ("日常简约", "上衣下摆落在哪里，决定了上下身的分界。往上收一点，裤腰或裙腰就成了焦点。"),
    "tee": ("休闲街头", "T 恤单穿时，先看肩缝落在哪里。肩缝贴近肩峰会显得利落，往外落一点，袖子就更松弛。"),
    "shirt": ("轻松通勤", "领尖把目光带向脸，门襟则引向腰间。解开一颗扣子，领边会从横向变成斜向。"),
    "bottom": ("日常简约", "从腰头顺着侧缝看到脚边。裤口放宽，鞋面露得就少，重心也更靠下。"),
    "wide_trousers": (
        "松弛剪裁",
        "阔腿裤的宽度从腰胯延续到脚边。上身稍微收短，裤腿的长线条更完整。",
    ),
    "onepiece": (
        "连贯长线",
        "连衣裙把上下身连在一起。照镜子时，先看腰节与最宽的裙摆之间留了多长一段。",
    ),
    "shoes": ("从鞋定比例", "让视线沿鞋口走到鞋尖。鞋头越宽、鞋底越厚，脚下的分量就越明显。"),
    "bag": ("配饰点睛", "把包底当作一条横线。它停在腰间或胯侧，整套衣服的视觉分界就跟着移动。"),
    "accessory": ("局部点睛", "把配饰放在素净的布面旁，再移到衣服边缘，对比它的轮廓在哪里最清晰。"),
}


def styling(body: Features) -> dict:
    details = set(body.details)
    style, cut = CUTS.get(body.subcategory, CUTS[body.category])
    if "skirt" in body.subcategory:
        style, cut = "轻盈层次", "裙腰决定起点，裙摆决定宽度。走两步，留意褶子在身体哪一侧先打开。"
    if body.category in ("top", "onepiece") and details & {"扭结", "打结"}:
        style = "极简雕塑感"
        cut = "褶线在结点汇合，视线自然停在扭结处。把附近的布料理平，褶子一紧一松的变化会更明显。"
    elif body.category == "top" and details & {"水洗", "做旧", "做旧水洗", "压字"}:
        style = "复古街头"
        cut = (
            "压字靠凸起处的光影显形。把衣服稍微转向侧光，字母的边缘会比正面看更清楚。"
            if "压字" in details
            else "水洗留下细碎的深浅变化。对比领边、袖口和衣身，看哪一处褪色最明显。"
        )
    elif body.category == "top" and "无袖" in details:
        style, cut = (
            "简洁肩线",
            "无袖把肩线和手臂之间的弧形露了出来。对比肩带与领口的宽度，看看视线先落在哪里。",
        )
    focus = color_note(body.color)
    for term, tip in [
        ("条纹", "条纹本身有节奏，搭一块大面积素色，眼睛就有了停顿。"),
        ("格纹", "从格纹里挑面积最小的颜色，让它在鞋或包上再出现一次。"),
        ("罗纹", "罗纹的细线在侧光下更清楚，和光滑的布面放在一起，凹凸感会更明显。"),
        ("翻领", "翻领的斜线把视线带回脸边，内搭的领口可以再低一点。"),
        ("落肩", "肩缝落到肩峰外，手臂上方会多出一小段柔和的弧线。"),
        ("水洗", "水洗的深浅过渡已经很丰富，搭一整块素色更容易看清它。"),
        ("无袖", "肩臂留出的空隙，和腰间密集的褶线正好形成疏密对比。"),
    ]:
        if term in details and term not in cut and (term != "无袖" or "结点" in cut):
            focus = tip
            break
    return {"style": style, "cut": cut, "focus": focus, "looks": pairings(body)}


def color_note(color: str | None) -> str:
    if not color:
        return "把照片调成黑白，看看哪两块衣料的边界最清楚。"
    if color in {"黑色", "藏蓝色", "棕色", "酒红色"}:
        return f"{color}把暗部连在一起。加一小块浅色，就能决定目光先落在哪里。"
    if color == "灰色":
        return "灰色配炭黑，深浅差会突出轮廓。换成近似的灰，就要靠光泽和纹理来分层。"
    if color in {"白色", "米色", "卡其色"}:
        return f"{color}配燕麦色，边界会柔和些。换成藏蓝，明暗交界的地方就成了视线的落点。"
    return f"让{color}只出现一次，周围换成灰、白或深蓝，观察哪种底色让它最鲜明。"
