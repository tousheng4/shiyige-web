"""向量相关操作：Qdrant Collection 管理、Embedding 生成、向量检索"""
import asyncio
import json
from uuid import UUID

from openai import OpenAI
from qdrant_client import QdrantClient, models

from core.config import settings

COLLECTION_PRODUCTS = "collection_products"
COLLECTION_USERS = "collection_users"
DIM = settings.EMBEDDING_DIM

_openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)


# ─── Collection 初始化 ─────────────────────────────────────────────────────────

def init_collections(client: QdrantClient) -> None:
    """创建 Qdrant 集合（幂等，已存在则跳过）"""
    existing = {c.name for c in client.get_collections().collections}

    if COLLECTION_PRODUCTS not in existing:
        client.create_collection(
            collection_name=COLLECTION_PRODUCTS,
            vectors_config=models.VectorParams(size=DIM, distance=models.Distance.COSINE),
        )

    if COLLECTION_USERS not in existing:
        client.create_collection(
            collection_name=COLLECTION_USERS,
            vectors_config=models.VectorParams(size=DIM, distance=models.Distance.COSINE),
        )


# ─── Embedding 生成 ───────────────────────────────────────────────────────────

def _embed(text: str) -> list[float]:
    """同步调用 OpenAI embedding API"""
    response = _openai_client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=text,
    )
    return response.data[0].embedding


async def generate_embedding(text: str) -> list[float]:
    """异步包装，避免阻塞事件循环"""
    return await asyncio.to_thread(_embed, text)


def generate_product_text(product) -> str:
    """拼接商品信息为 embedding 文本"""
    tags = product.tags if isinstance(product.tags, list) else []
    if isinstance(product.tags, str):
        try:
            tags = json.loads(product.tags)
        except Exception:
            tags = []
    tag_str = " ".join(tags)
    return f"{product.name} {product.description or ''} {tag_str}".strip()


def generate_user_preference_text(behaviors: list, weight_map: dict) -> str:
    """按权重聚合用户行为文本"""
    weighted: dict[str, float] = {}
    for b in behaviors:
        pid = str(b.product_id)
        w = weight_map.get(b.behavior_type, 0.1)
        weighted[pid] = weighted.get(pid, 0.0) + w

    # 按权重排序，取 top 行为对应 product_id（文本形式）
    sorted_pids = sorted(weighted, key=weighted.__getitem__, reverse=True)[:20]
    return " ".join(sorted_pids)


# ─── Qdrant 操作 ──────────────────────────────────────────────────────────────

def _upsert_product(client: QdrantClient, product_id: str, vector: list[float], payload: dict) -> None:
    client.upsert(
        collection_name=COLLECTION_PRODUCTS,
        points=[models.PointStruct(id=product_id, vector=vector, payload=payload)],
    )


def _upsert_user(client: QdrantClient, user_id: str, vector: list[float]) -> None:
    client.upsert(
        collection_name=COLLECTION_USERS,
        points=[models.PointStruct(id=user_id, vector=vector, payload={"user_id": user_id})],
    )


def _delete_user(client: QdrantClient, user_id: str) -> None:
    client.delete(
        collection_name=COLLECTION_USERS,
        points_selector=models.PointIdsList(points=[user_id]),
    )


def _search_products(
    client: QdrantClient,
    vector: list[float],
    limit: int,
    category_id: str | None,
    exclude_ids: list[str],
) -> list[str]:
    query_filter = None
    conditions = []
    if category_id:
        conditions.append(models.FieldCondition(key="category_id", match=models.MatchValue(value=category_id)))
    if exclude_ids:
        conditions.append(models.Filter(must_not=[
            models.FieldCondition(key="product_id", match=models.MatchAny(any=exclude_ids))
        ]))
    if conditions:
        query_filter = models.Filter(must=conditions)

    results = client.search(
        collection_name=COLLECTION_PRODUCTS,
        query_vector=vector,
        limit=limit + len(exclude_ids),
        query_filter=query_filter,
    )
    ids = [r.id for r in results if r.id not in exclude_ids]
    return ids[:limit]


def _search_user_recs(
    client: QdrantClient,
    vector: list[float],
    limit: int,
    exclude_ids: list[str],
) -> list[str]:
    query_filter = None
    if exclude_ids:
        query_filter = models.Filter(must_not=[
            models.FieldCondition(key="product_id", match=models.MatchAny(any=exclude_ids))
        ])
    results = client.search(
        collection_name=COLLECTION_PRODUCTS,
        query_vector=vector,
        limit=limit,
        query_filter=query_filter,
    )
    return [r.id for r in results]


# ─── 公开异步接口 ─────────────────────────────────────────────────────────────

async def upsert_product_vector(
    client: QdrantClient,
    product_id: str,
    vector: list[float],
    payload: dict,
) -> None:
    await asyncio.to_thread(_upsert_product, client, product_id, vector, payload)


async def upsert_user_vector(client: QdrantClient, user_id: str, vector: list[float]) -> None:
    await asyncio.to_thread(_upsert_user, client, user_id, vector)


async def delete_user_vector(client: QdrantClient, user_id: str) -> None:
    await asyncio.to_thread(_delete_user, client, user_id)


async def search_similar_products(
    client: QdrantClient,
    vector: list[float],
    limit: int = 10,
    category_id: str | None = None,
    exclude_ids: list[str] | None = None,
) -> list[str]:
    return await asyncio.to_thread(
        _search_products, client, vector, limit, category_id, exclude_ids or []
    )


async def search_user_recommendations(
    client: QdrantClient,
    user_vector: list[float],
    limit: int = 20,
    exclude_product_ids: list[str] | None = None,
) -> list[str]:
    return await asyncio.to_thread(
        _search_user_recs, client, user_vector, limit, exclude_product_ids or []
    )
