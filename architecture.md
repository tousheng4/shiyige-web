# 项目架构文档

## 目录结构

| 文件/目录 | 作用 |
|-----------|------|
| `shiyige/` | 项目根目录 |
| `shiyige/backend/` | Python FastAPI 后端项目 |
| `shiyige/backend/apps/` | 业务模块，按功能划分 |
| `shiyige/backend/apps/users/` | 用户认证模块（注册/登录） |
| `shiyige/backend/apps/products/` | 商品模块（商品/分类/收藏） |
| `shiyige/backend/apps/cart/` | 购物车模块 |
| `shiyige/backend/apps/orders/` | 订单模块 |
| `shiyige/backend/apps/recommend/` | 推荐模块（行为采集/向量召回） |
| `shiyige/backend/core/` | 核心共享模块（配置/数据库/安全/Qdrant） |
| `shiyige/backend/migrations/` | Alembic 数据库迁移文件 |
| `shiyige/backend/scripts/` | 工具脚本（初始化/种子数据/向量重建） |
| `shiyige/backend/tests/` | 后端测试 |
| `shiyige/backend/pyproject.toml` | 后端 Python 项目配置和依赖清单 |
| `shiyige/backend/.env.example` | 环境变量示例文件 |
| `shiyige/docker-compose.yml` | Docker Compose 配置（MySQL/Qdrant/Redis） |
| `shiyige/frontend/` | Next.js 前端项目（App Router + TailwindCSS + Zustand） |

## 核心模块文件说明

| 文件 | 作用 |
|------|------|
| `core/config.py` | pydantic-settings 读取环境变量（DATABASE_URL/REDIS_URL/QDRANT_URL/JWT_SECRET/OPENAI_API_KEY 等），所有配置集中在此 |
| `core/database.py` | SQLAlchemy AsyncEngine 和 AsyncSession factory，`get_db()` 依赖注入函数 |
| `core/security.py` | JWT 令牌创建/验证、密码哈希/校验工具 |
| `core/errors.py` | 统一业务异常类（NotFoundError/UnauthorizedError/ValidationError/DuplicateError）及 FastAPI 全局 handler |
| `core/qdrant.py` | Qdrant 客户端单例，用于向量数据库操作 |

## 数据模型文件说明

| 文件 | 作用 |
|------|------|
| `apps/schemas/base.py` | SQLAlchemy Base 基类、GUID（UUID TypeDecorator）、DateTimeUTC |
| `apps/users/models.py` | User 模型：id/email/password_hash/nickname/timestamps |
| `apps/products/models.py` | Category（树形自引用）、Product（name/price/stock/images/tags）、Favorite（unique user_id+product_id） |
| `apps/cart/models.py` | Cart（1:1 user）、CartItem（cart_id+product_id+quantity） |
| `apps/orders/models.py` | Order（status/total_price/shipping）、OrderItem（quantity/price）、OrderStatus 枚举 |
| `apps/recommend/models.py` | UserBehavior（user_id/product_id/behavior_type）、BehaviorType 枚举（browse/cart/favorite/purchase） |

## Alembic 迁移

| 文件 | 作用 |
|------|------|
| `migrations/env.py` | Alembic 异步迁移配置，引入 Base 和 settings.DATABASE_URL |
| `alembic.ini` | Alembic 配置文件，sqlalchemy.url 指向 MySQL |
| `migrations/script.py.mako` | 迁移文件模板 |
| `migrations/versions/001_initial.py` | 初始迁移：创建 users/categories/products/favorites/carts/cart_items/orders/order_items/user_behaviors 表 |
| `scripts/init_db.py` | 数据库初始化脚本：运行 `alembic upgrade head` 执行所有迁移 |
| `scripts/seed_data.py` | 种子数据脚本：创建 27 个分类（含二级分类）和 28 个古风商品 |

## 商品模块文件说明

| 文件 | 作用 |
|------|------|
| `apps/products/schemas.py` | Pydantic 模型：CategoryCreate/Response、ProductCreate/Update/Response/ListResponse、FavoriteCreate/Response |
| `apps/products/service.py` | 业务逻辑：get_categories、get_products（分页/筛选/搜索）、create_product、update_product_stock、add/remove/get_favorites |
| `apps/products/router.py` | API 路由：GET/POST /categories、GET/POST /products、GET /products/{id}、POST/GET/DELETE /favorites |

## 认证模块文件说明

| 文件 | 作用 |
|------|------|
| `apps/users/schemas.py` | Pydantic 请求/响应模型：UserCreate/UserLogin/UserResponse/TokenResponse |
| `apps/users/service.py` | 业务逻辑：register_user（注册）、authenticate_user（登录）、get_user_by_id |
| `apps/users/router.py` | API 路由：POST /auth/register、POST /auth/login、GET /users/me |

## 购物车模块文件说明

| 文件 | 作用 |
|------|------|
| `apps/cart/schemas.py` | Pydantic 模型：CartItemCreate/Update、CartItemResponse、CartResponse |
| `apps/cart/service.py` | 业务逻辑：get_or_create_cart、add_item（库存校验）、update_item、remove_item、clear_cart |
| `apps/cart/router.py` | API 路由：GET /cart、POST /cart/items、PUT /cart/items/{id}、DELETE /cart/items/{id} |

## 订单模块文件说明

| 文件 | 作用 |
|------|------|
| `apps/orders/schemas.py` | Pydantic 模型：OrderCreate、OrderItemResponse、OrderResponse、OrderListResponse |
| `apps/orders/service.py` | 业务逻辑：create_order（从购物车读取、扣减库存、清空购物车、记录 purchase 行为）、get_orders、get_order_by_id |
| `apps/orders/router.py` | API 路由：POST /orders、GET /orders、GET /orders/{id} |

## 推荐模块文件说明

| 文件 | 作用 |
|------|------|
| `apps/recommend/schemas.py` | Pydantic 模型：BehaviorCreate、BehaviorResponse |
| `apps/recommend/service.py` | 业务逻辑：record_behavior（权重 browse=0.2/cart=0.5/favorite=0.7/purchase=1.0）、get_user_behaviors、update_user_vector、recommend_personal、recommend_similar |
| `apps/recommend/router.py` | API 路由：POST /behaviors、GET /recommend/personal、GET /recommend/similar/{product_id} |
| `apps/recommend/vector.py` | 向量核心：init_collections、generate_embedding、generate_product_text、generate_user_preference_text、upsert/search Qdrant 操作 |
| `scripts/rebuild_vectors.py` | 商品向量初始化脚本：从数据库读取商品，生成 embedding，批量写入 Qdrant collection_products |

## 前端目录结构

| 文件/目录 | 作用 |
|-----------|------|
| `frontend/app/` | Next.js App Router 页面：/、/products、/products/[id]、/cart、/orders、/login、/register、/recommend |
| `frontend/components/` | React 组件：layout/Header.tsx、product/ProductCard.tsx |
| `frontend/lib/api.ts` | API 客户端：封装 fetch，自动附加 Authorization header，导出 authApi/productsApi/cartApi/ordersApi/favoritesApi/recommendApi |
| `frontend/store/index.ts` | Zustand Store：useAuthStore（user/token/login/logout）、useCartStore（items/totalPrice） |
| `frontend/types/index.ts` | TypeScript 类型：User/Product/Category/Cart/CartItem/Order/OrderItem/ProductListResponse/TokenResponse |
| `frontend/app/globals.css` | 敦煌配色 CSS 变量：石青/赭石/朱砂/藤黄/绢帛/墨黑 |

## 入口文件

| 文件 | 作用 |
|------|------|
| `main.py` | FastAPI 应用入口，注册所有 router 和全局异常 handler |
| `apps/models.py` | 统一导入所有模型，确保 SQLAlchemy 关系解析时所有类已加载 |
