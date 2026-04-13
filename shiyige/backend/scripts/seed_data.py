"""种子数据脚本：创建分类和商品数据"""
import asyncio
import uuid

import apps.models  # noqa: F401 — 确保所有模型已加载

from sqlalchemy import select

from apps.products.models import Category, Product
from apps.products.service import create_category, create_product
from core.database import async_session_factory


CATEGORIES = [
    {"name": "汉服", "children": [{"name": "女装"}, {"name": "男装"}, {"name": "配饰"}]},
    {"name": "首饰配饰", "children": [{"name": "发簪"}, {"name": "耳饰"}, {"name": "手链"}, {"name": "项链"}]},
    {"name": "瓷器茶具", "children": [{"name": "茶具套装"}, {"name": "茶杯"}, {"name": "茶盘"}, {"name": "茶叶罐"}]},
    {"name": "书画艺术品", "children": [{"name": "书法"}, {"name": "国画"}, {"name": "印章"}]},
    {"name": "香道", "children": [{"name": "线香"}, {"name": "香炉"}, {"name": "香具套装"}]},
    {"name": "文房四宝", "children": [{"name": "毛笔"}, {"name": "墨"}, {"name": "纸"}, {"name": "砚"}]},
    {"name": "文创", "children": []},
]

PRODUCTS = [
    {"name": "敦煌飞天书签", "description": "敦煌壁画风格金属书签，飞天造型，精美细致", "price": 68.00, "stock": 100, "tags": ["书签", "敦煌", "金属"], "images": []},
    {"name": "青瓷茶具套装", "description": "龙泉青瓷功夫茶具套装，包含茶壶、茶杯、公道杯", "price": 398.00, "stock": 50, "tags": ["茶具", "青瓷", "龙泉"], "images": []},
    {"name": "汉服曲裾深衣", "description": "改良款汉服曲裾，日常可穿，棉麻材质", "price": 358.00, "stock": 30, "tags": ["汉服", "曲裾", "棉麻"], "images": []},
    {"name": "红木印章", "description": "寿山石印面，红木印身，可定制姓名", "price": 168.00, "stock": 80, "tags": ["印章", "寿山石", "红木"], "images": []},
    {"name": "檀木发簪", "description": "老山檀香木发簪，手工雕刻梅花", "price": 128.00, "stock": 60, "tags": ["发簪", "檀木", "手工"], "images": []},
    {"name": "敦煌壁画丝巾", "description": "100%真丝方巾，敦煌飞天图案，高级定制", "price": 288.00, "stock": 40, "tags": ["丝巾", "敦煌", "真丝"], "images": []},
    {"name": "汝窑茶盏", "description": "汝窑开片茶盏，手工拉坯，天青色釉", "price": 228.00, "stock": 45, "tags": ["茶盏", "汝窑", "天青"], "images": []},
    {"name": "古风线香套装", "description": "沉香线香礼盒，含香炉，附赠香针", "price": 158.00, "stock": 70, "tags": ["线香", "沉香", "香道"], "images": []},
    {"name": "徽墨油烟墨条", "description": "安徽歙砚墨厂出品，油烟墨条，书法专用", "price": 88.00, "stock": 90, "tags": ["墨", "徽墨", "书法"], "images": []},
    {"name": "湖笔狼毫毛笔", "description": "浙江湖州产狼毫毛笔，初学者适用", "price": 48.00, "stock": 120, "tags": ["毛笔", "湖笔", "狼毫"], "images": []},
    {"name": "古法造纸体验包", "description": "古法造纸体验套装，包含竹帘、纸浆、模具", "price": 78.00, "stock": 55, "tags": ["造纸", "手工", "文创"], "images": []},
    {"name": "铜胎掐丝珐琅书签", "description": "景泰蓝工艺铜胎书签，敦煌花纹", "price": 98.00, "stock": 65, "tags": ["书签", "景泰蓝", "敦煌"], "images": []},
    {"name": "汉服发带", "description": "丝质汉服发带，飘逸款，多色可选", "price": 38.00, "stock": 200, "tags": ["发带", "汉服", "丝带"], "images": []},
    {"name": "银镂空耳坠", "description": "苗银镂空耳坠，蝴蝶纹样，苗族非遗工艺", "price": 188.00, "stock": 35, "tags": ["耳饰", "苗银", "非遗"], "images": []},
    {"name": "端砚石茶盘", "description": "广东肇庆端砚石茶盘，天然石皮，随形设计", "price": 680.00, "stock": 15, "tags": ["茶盘", "端砚", "石雕"], "images": []},
    {"name": "敦煌九色鹿挂画", "description": "敦煌研究院授权复制画，九色鹿经典形象", "price": 328.00, "stock": 25, "tags": ["挂画", "敦煌", "九色鹿"], "images": []},
    {"name": "古琴减字谱字帖", "description": "古琴减字谱入门字帖，附教学视频二维码", "price": 58.00, "stock": 85, "tags": ["字帖", "古琴", "减字谱"], "images": []},
    {"name": "手工松烟墨", "description": "古法松烟墨条，桐油烧烟制成，适合工笔", "price": 128.00, "stock": 50, "tags": ["墨", "松烟", "工笔"], "images": []},
    {"name": "螺钿发钗", "description": "螺钿镶嵌发钗，蝶恋花纹，光泽绚丽", "price": 218.00, "stock": 40, "tags": ["发簪", "螺钿", "镶嵌"], "images": []},
    {"name": "建盏茶盏", "description": "福建建阳建盏，兔毫纹，柴烧工艺", "price": 198.00, "stock": 60, "tags": ["茶盏", "建盏", "兔毫"], "images": []},
    {"name": "古籍善本复制本", "description": "《天工开物》古籍复制本，宣纸印刷", "price": 128.00, "stock": 40, "tags": ["古籍", "仿古", "宣纸"], "images": []},
    {"name": "古风香囊", "description": "苏绣香囊，草药填充，可悬挂佩戴", "price": 68.00, "stock": 110, "tags": ["香囊", "苏绣", "草药"], "images": []},
    {"name": "紫砂壶", "description": "宜兴紫砂壶，仿古石瓢，段泥制作", "price": 458.00, "stock": 20, "tags": ["紫砂壶", "宜兴", "仿古"], "images": []},
    {"name": "和田玉无事牌", "description": "新疆和田白玉无事牌吊坠，18K金扣", "price": 1280.00, "stock": 10, "tags": ["玉佩", "和田玉", "吊坠"], "images": []},
    {"name": "敦煌壁画扑克牌", "description": "敦煌研究院授权，54张壁画图案扑克", "price": 38.00, "stock": 150, "tags": ["扑克", "敦煌", "文创"], "images": []},
    {"name": "古风折扇", "description": "苏工泥金扇面，竹骨，泥金蝴蝶兰", "price": 88.00, "stock": 75, "tags": ["折扇", "苏工", "泥金"], "images": []},
    {"name": "青铜器复制摆件", "description": "西周青铜鼎复制品，饕餮纹，案头摆件", "price": 368.00, "stock": 20, "tags": ["摆件", "青铜器", "仿古"], "images": []},
    {"name": "竹雕笔筒", "description": "浙派竹雕笔筒，竹林七贤图，精工细雕", "price": 328.00, "stock": 30, "tags": ["笔筒", "竹雕", "文房"], "images": []},
]


async def seed_categories(session) -> dict[str, uuid.UUID]:
    category_map = {}
    for cat in CATEGORIES:
        parent = await create_category(session, CategoryCreate(name=cat["name"]))
        category_map[cat["name"]] = parent.id
        for child in cat.get("children", []):
            child_cat = await create_category(session, CategoryCreate(name=child["name"], parent_id=parent.id))
            category_map[child["name"]] = child_cat.id
    return category_map


async def seed_products(session, category_map: dict[str, uuid.UUID]):
    # tag到分类名的映射
    tag_to_category = {
        # 书画艺术品
        "书签": "书画艺术品",
        "印章": "印章",
        "挂画": "国画",
        # 瓷器茶具
        "茶具": "茶具套装",
        "茶杯": "茶杯",
        "茶盏": "茶杯",
        "茶盘": "茶盘",
        "紫砂壶": "茶杯",
        "建盏": "茶杯",
        "汝窑": "茶杯",
        # 汉服
        "汉服": "汉服",
        "发带": "配饰",
        # 首饰配饰
        "发簪": "发簪",
        "耳饰": "耳饰",
        "手链": "手链",
        "项链": "项链",
        "银镂空": "耳饰",
        "螺钿": "发簪",
        "玉佩": "配饰",
        # 香道
        "线香": "线香",
        "香炉": "香炉",
        "香囊": "香具套装",
        # 文房四宝
        "毛笔": "毛笔",
        "墨": "墨",
        "纸": "纸",
        "砚": "砚",
        "字帖": "书法",
        "造纸": "纸",
        # 配饰
        "丝巾": "配饰",
        # 文创
        "扑克": "文创",
        "古籍": "书画艺术品",
        "折扇": "配饰",
        "青铜器": "书画艺术品",
        "竹雕": "文房四宝",
    }

    for prod in PRODUCTS:
        cat_id = None
        tags = prod.get("tags", [])
        # 遍历tags找匹配的分类
        for tag in tags:
            cat_name = tag_to_category.get(tag)
            if cat_name and cat_name in category_map:
                cat_id = category_map[cat_name]
                break
        data = ProductCreate(
            name=prod["name"],
            description=prod["description"],
            price=prod["price"],
            stock=prod["stock"],
            tags=prod["tags"],
            images=prod.get("images", []),
            category_id=cat_id,
        )
        await create_product(session, data)


async def main() -> None:
    async with async_session_factory() as session:
        # 检查是否已有数据
        result = await session.execute(select(Category).limit(1))
        if result.scalar_one_or_none():
            print("数据已存在，跳过种子数据")
            return

        print("创建分类...")
        category_map = await seed_categories(session)
        print(f"创建了 {len(category_map)} 个分类")

        print("创建商品...")
        await seed_products(session, category_map)
        print(f"创建了 {len(PRODUCTS)} 个商品")

        await session.commit()
        print("种子数据创建完成！")


if __name__ == "__main__":
    from apps.products.schemas import CategoryCreate, ProductCreate
    asyncio.run(main())
