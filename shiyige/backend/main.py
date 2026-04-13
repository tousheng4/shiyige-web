from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import apps.models  # noqa: F401 — 确保所有模型已加载，关系解析正常
from apps.users.router import auth_router, users_router
from apps.products.router import router as products_router, favorites_router
from apps.cart.router import router as cart_router
from apps.orders.router import router as orders_router
from apps.recommend.router import behavior_router, recommend_router
from core.errors import register_errors

app = FastAPI(title="Shiyige API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_errors(app)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(products_router, prefix="/api/v1")
app.include_router(favorites_router, prefix="/api/v1")
app.include_router(cart_router, prefix="/api/v1")
app.include_router(orders_router, prefix="/api/v1")
app.include_router(behavior_router, prefix="/api/v1")
app.include_router(recommend_router, prefix="/api/v1")
