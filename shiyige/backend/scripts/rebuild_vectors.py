"""从数据库读取所有商品，生成向量，批量写入 Qdrant"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import apps.models  # noqa: F401
from sqlalchemy import select
from core.database import async_session_factory
from core.qdrant import qdrant_client
from apps.products.models import Product
from apps.recommend.vector import (
    init_collections,
    generate_product_text,
    generate_embedding,
    upsert_product_vector,
)


async def rebuild():
    print("初始化 Qdrant Collections ...")
    init_collections(qdrant_client)

    async with async_session_factory() as session:
        stmt = select(Product).where(Product.is_active == True)  # noqa: E712
        result = await session.execute(stmt)
        products = list(result.scalars())

    print(f"共 {len(products)} 件商品，开始生成向量 ...")
    for i, product in enumerate(products, 1):
        text = generate_product_text(product)
        vector = await generate_embedding(text)
        payload = {
            "product_id": str(product.id),
            "category_id": str(product.category_id) if product.category_id else None,
            "name": product.name,
            "tags": product.tags if isinstance(product.tags, list) else [],
        }
        await upsert_product_vector(qdrant_client, str(product.id), vector, payload)
        print(f"  [{i}/{len(products)}] {product.name}")

    print("向量写入完成！")


if __name__ == "__main__":
    asyncio.run(rebuild())
