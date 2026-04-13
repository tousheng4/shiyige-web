# 古风文化商品智能推荐购物平台 - 实施计划

## 项目总览
- **前端**: Next.js (React) + TypeScript + TailwindCSS，端口 3000
- **后端**: Python FastAPI + SQLAlchemy 2.0 + Pydantic v2，端口 8000
- **数据库**: MySQL 8.0（docker），端口 3306
- **向量数据库**: Qdrant（docker），端口 6333
- **缓存**: Redis（docker），端口 6379
- **Embedding**: OpenAI text-embedding-3-small，1536维

---

## 第一阶段：项目脚手架

### Step 1.1 - 创建项目目录结构
**做什么:** 创建根目录 `shangguji/`，包含 `frontend/` 和 `backend/`，backend 下创建 `apps/`（users/products/cart/orders/recommend）、`core/`、`scripts/`、`tests/`、`migrations/`。

**验证:** 运行 `ls -R shangguji/` 确认目录树完整。

---

### Step 1.2 - 编写 docker-compose.yml
**做什么:** 在 `shangguji/` 创建 `docker-compose.yml`，配置 MySQL 8.0（端口 3306）、Qdrant（6333/6334）、Redis（6379），设置环境变量和数据卷。

**验证:** `docker compose config` 语法正确；`docker compose up -d` 启动成功；`docker compose ps` 三容器均 running。

---

### Step 1.3 - 配置后端依赖
**做什么:** 创建 `backend/pyproject.toml`，包含: fastapi, uvicorn[standard], sqlalchemy[asyncio], aiomysql, pydantic, pydantic-settings, python-jose[cryptography], passlib[bcrypt], qdrant-client, redis, openai, alembic, python-multipart, pytest, pytest-asyncio。创建 `backend/.env.example`。

**验证:** `cd backend && pip install -e .` 无错误；`python -c "import fastapi, sqlalchemy, qdrant_client"` 无错误。

---

### Step 1.4 - 创建 core 核心模块
**做什么:** 创建以下文件：
- `backend/core/__init__.py`
- `backend/core/config.py`: pydantic-settings 读取环境变量（DATABASE_URL, REDIS_URL, QDRANT_URL, JWT_SECRET, OPENAI_API_KEY, ACCESS_TOKEN_EXPIRE_MINUTES）
- `backend/core/database.py`: async engine + session factory
- `backend/core/security.py`: hash_password, verify_password, create_access_token, verify_token
- `backend/core/errors.py`: NotFoundError, UnauthorizedError, ValidationError, global exception handler
- `backend/core/qdrant.py`: qdrant_client 初始化

**验证:** `python -c "from core.config import settings; print(settings.DATABASE_URL)"` 输出正确；`python -c "from core.security import create_access_token; print(create_access_token({'sub': 'test'}))"` 输出 JWT 字符串。

---

### Step 1.5 - 创建前端 Next.js 项目
**做什么:** 在 `frontend/` 运行 `npx create-next-app@latest . --typescript --tailwind --app --src-dir=false --import-alias="@/*" --use-npm`。在 `tailwind.config.ts` 中配置敦煌配色主题（石青#2E7D6B、赭石#A0522D、朱砂#C94043、藤黄#E6A817、绢帛米白#F5F0E8、墨黑#1A1A1A）。

**验证:** `cd frontend && npm install && npm run dev` 启动成功，访问 localhost:3000 显示页面。

---

## 第二阶段：数据库层

### Step 2.1 - 配置 Alembic 迁移
**做什么:** 在 `backend/` 运行 `alembic init migrations`，配置 `alembic.ini` 中的数据库 URL，创建 `migrations/env.py` 引入所有模型基类。

**验证:** `alembic current` 无错误输出。

---

### Step 2.2 - 创建 Base 和 UUID 类型
**做什么:** 创建 `backend/apps/schemas/base.py`，定义 Base 类、UUID 类型（作为 SQLAlchemy TypeDecorator）、DateTime 类型。

**验证:** `python -c "from apps.schemas.base import Base"` 无错误。

---

### Step 2.3 - 创建所有 SQLAlchemy 模型
**做什么:** 按以下顺序创建（每个模块独立文件）：
- `backend/apps/users/models.py`: User（id, email, password_hash, nickname, created_at, updated_at；unique email）
- `backend/apps/products/models.py`: Category（id, name, parent_id 自引用）, Product（id, name, description, category_id FK, price, stock, images JSON, tags JSON, is_active, created_at, updated_at）, Favorite（id, user_id FK, product_id FK, created_at；unique user_id+product_id）
- `backend/apps/cart/models.py`: Cart（id, user_id FK unique）, CartItem（id, cart_id FK, product_id FK, quantity）
- `backend/apps/orders/models.py`: Order（id, user_id FK, status ENUM[pending/paid/shipped/delivered/cancelled], total_price, shipping_name/phone/address, created_at, updated_at）, OrderItem（id, order_id FK, product_id FK, quantity, price）
- `backend/apps/recommend/models.py`: UserBehavior（id, user_id FK, product_id FK, behavior_type ENUM[browse/cart/favorite/purchase], created_at；索引 user_id+created_at, product_id）

**验证:** `python -c "from apps.users.models import User; from apps.products.models import Product; from apps.cart.models import Cart; from apps.orders.models import Order; from apps.recommend.models import UserBehavior; print('all models ok')"` 无错误。

---

### Step 2.4 - 执行数据库迁移
**做什么:** 运行 `alembic revision --autogenerate -m "initial"` 生成迁移文件，运行 `alembic upgrade head` 执行。

**验证:** `alembic current` 显示当前版本；MySQL 中 `SHOW TABLES` 看到所有 9 张表（users, categories, products, favorites, carts, cart_items, orders, order_items, user_behaviors）。

---

### Step 2.5 - 创建数据库初始化脚本
**做什么:** 创建 `backend/scripts/init_db.py`，运行 alembic upgrade head。

**验证:** `python scripts/init_db.py` 无错误。

---

## 第三阶段：认证模块（users）

### Step 3.1 - 创建 users Schema 和 Service
**做什么:**
- `backend/apps/users/schemas.py`: UserCreate(email, password, nickname?), UserLogin(email, password), UserResponse(id, email, nickname, created_at), TokenResponse(access_token, token_type, user)
- `backend/apps/users/service.py`: register_user（检查邮箱唯一、哈希密码、创建用户、生成JWT）, authenticate_user（验证密码、生成JWT）, get_user_by_id

**验证:** `python -c "from apps.users.schemas import UserCreate; print(UserCreate.model_json_schema())"` 输出正确 schema。

---

### Step 3.2 - 创建 users Router 并注册
**做什么:** 创建 `backend/apps/users/router.py`，定义 POST /auth/register, POST /auth/login, GET /users/me。在 `backend/main.py` 注册 router，前缀 `/api/v1`。

**验证:** 启动 `uvicorn main:app --port 8000`，访问 `/docs` 看到 auth 和 users 路由；`curl -X POST http://localhost:8000/api/v1/auth/register -H "Content-Type: application/json" -d '{"email":"test@test.com","password":"test123"}'` 返回 201 和 token。

---

### Step 3.3 - 认证功能测试
**做什么:**
1. POST /auth/register 新用户 → 返回 201 + access_token
2. POST /auth/login 同邮箱 → 返回 200 + access_token
3. GET /users/me 带正确 token → 返回 200 + 用户信息
4. GET /users/me 不带 token → 返回 401
5. POST /auth/register 同邮箱 → 返回 400

**验证:** 所有 curl 命令返回预期状态码和数据。

---

## 第四阶段：商品模块（products + categories + favorites）

### Step 4.1 - 创建 categories
**做什么:**
- `backend/apps/products/schemas.py`: CategoryCreate, CategoryResponse, CategoryTreeResponse
- `backend/apps/products/service.py`: get_categories（支持树形结构）, get_category_by_id
- `backend/apps/products/router.py`: GET /categories

**验证:** GET /api/v1/categories 返回 200 和分类列表。

---

### Step 4.2 - 创建 products
**做什么:**
- `backend/apps/products/schemas.py`: ProductCreate, ProductUpdate, ProductResponse, ProductListResponse（items[], total, page, size）
- `backend/apps/products/service.py`: get_products（支持 category_id 筛选、keyword 搜索、分页）, get_product_by_id, create_product, update_product_stock
- `backend/apps/products/router.py`: GET /products, GET /products/{id}

**验证:** GET /api/v1/products?page=1&size=10 返回分页商品；GET /api/v1/products?category=xxx 正确筛选；GET /api/v1/products/{uuid} 返回单个商品。

---

### Step 4.3 - 创建 favorites
**做什么:**
- `backend/apps/products/service.py` 添加: add_favorite, remove_favorite, get_user_favorites
- `backend/apps/products/router.py` 添加: POST /favorites, DELETE /favorites/{product_id}, GET /favorites

**验证:** POST /api/v1/favorites（带token）→ 201；DELETE → 204；GET → 200 列表。

---

### Step 4.4 - 创建种子数据脚本
**做什么:** 创建 `backend/scripts/seed_data.py`，创建 5-10 个分类（含二级分类）和 20-30 个古风商品（汉服/配饰/瓷器/书画/香道/文房），每个商品有 name/description/category_id/price/stock/images(JSON)/tags(JSON)。

**验证:** 运行 `python scripts/seed_data.py` 无错误；MySQL 中 `SELECT COUNT(*) FROM products` 返回 20+。

---

## 第五阶段：购物车模块（cart）

### Step 5.1 - 创建 cart Schema 和 Service
**做什么:**
- `backend/apps/cart/schemas.py`: CartItemCreate(product_id, quantity), CartItemUpdate(quantity), CartItemResponse, CartResponse
- `backend/apps/cart/service.py`: get_or_create_cart, add_item（检查库存）, update_item, remove_item, clear_cart

**验证:** `python -c "from apps.cart.schemas import CartItemCreate"` 无错误。

---

### Step 5.2 - 创建 cart Router 并注册
**做什么:** `backend/apps/cart/router.py`: GET /cart, POST /cart/items, PUT /cart/items/{id}, DELETE /cart/items/{id}。在 main.py 注册。

**验证:** 登录后 POST /api/v1/cart/items → 201；GET /api/v1/cart → 200；PUT → 200；DELETE → 204。

---

## 第六阶段：订单模块（orders）

### Step 6.1 - 创建 order Schema 和 Service
**做什么:**
- `backend/apps/orders/schemas.py`: OrderCreate(shipping_name, shipping_phone, shipping_address), OrderResponse（含 items）, OrderListResponse
- `backend/apps/orders/service.py`: create_order（从购物车读取商品、生成 Order 和 OrderItem、扣减 stock、清空购物车、记录 purchase 行为）, get_orders, get_order_by_id

**验证:** `python -c "from apps.orders.schemas import OrderCreate"` 无错误。

---

### Step 6.2 - 创建 order Router 并注册
**做什么:** `backend/apps/orders/router.py`: POST /orders, GET /orders, GET /orders/{id}。在 main.py 注册。

**验证:** POST /api/v1/orders 创建订单 → 201；GET /api/v1/orders → 200 列表；GET /api/v1/orders/{id} → 200 详情；订单创建后购物车已清空。

---

## 第七阶段：行为采集模块

### Step 7.1 - 创建 behavior Schema 和 Service
**做什么:**
- `backend/apps/recommend/schemas.py`: BehaviorCreate(product_id, behavior_type), BehaviorResponse
- `backend/apps/recommend/service.py`: record_behavior（写入 user_behaviors 表，权重 browse=0.2/cart=0.5/favorite=0.7/purchase=1.0）

**验证:** `python -c "from apps.recommend.schemas import BehaviorCreate; print(BehaviorCreate.model_json_schema())"` 无错误。

---

### Step 7.2 - 创建 behavior Router 并注册
**做什么:** `backend/apps/recommend/router.py`: POST /behaviors。在 main.py 注册。

**验证:** POST /api/v1/behaviors 带 token → 201。

---

### Step 7.3 - 集成自动行为上报
**做什么:** 在以下位置自动调用 record_behavior：
- `backend/apps/products/router.py`: GET /products/{id} → browse
- `backend/apps/cart/router.py`: POST /cart/items → cart
- `backend/apps/products/router.py`: POST /favorites → favorite
- `backend/apps/orders/service.py`: create_order → purchase

**验证:** 访问商品详情后 `SELECT * FROM user_behaviors WHERE behavior_type='browse'` 有记录；加购后有 cart 记录；收藏后有 favorite 记录；下单后有 purchase 记录。

---

## 第八阶段：向量系统（Qdrant）

### Step 8.1 - 创建 Qdrant Collection
**做什么:** 在 `backend/apps/recommend/vector.py` 中创建：
- `collection_products`: 向量维度 1536，Distance Cosine，payload: product_id, category_id, name, tags
- `collection_users`: 向量维度 1536，Distance Cosine，payload: user_id

**验证:** 访问 http://localhost:6333/dashboard，确认两个 collection 存在且点数量为 0。

---

### Step 8.2 - 创建 Embedding 生成函数
**做什么:** 在 `backend/apps/recommend/vector.py` 添加：
- `generate_product_text(product)`: 拼接 name + description + tags 为待 embedding 文本
- `generate_product_embedding(text)`: 调用 OpenAI API 生成 1536 维向量
- `generate_user_preference_text(user_behaviors)`: 按权重聚合用户行为生成文本

**验证:** `python -c "from apps.recommend.vector import generate_product_embedding; v = generate_product_embedding('敦煌飞天书签'); print(len(v))"` 输出 1536。

---

### Step 8.3 - 创建向量操作函数
**做什么:** 在 `backend/apps/recommend/vector.py` 添加：
- `upsert_product_vector(product_id, vector, payload)`
- `upsert_user_vector(user_id, vector)`
- `delete_user_vector(user_id)`
- `search_similar_products(vector, limit, filter_category)`
- `search_user_recommendations(user_vector, limit, exclude_product_ids)`

**验证:** 调用后 Qdrant 中可查到对应 point。

---

### Step 8.4 - 创建商品向量初始化脚本并执行
**做什么:** 创建 `backend/scripts/rebuild_vectors.py`，从数据库读取所有商品，生成向量，批量 upsert 到 `collection_products`。运行脚本。

**验证:** Qdrant API `GET /collections/collection_products/points/count` 返回数量 = 商品数量（约 20-30）。

---

## 第九阶段：推荐模块

### Step 9.1 - 创建用户向量更新函数
**做什么:** 在 `backend/apps/recommend/service.py` 添加 `update_user_vector(user_id)`：从 user_behaviors 表读取最近行为，按权重聚合生成文本，调用 embedding 生成向量，更新到 Qdrant `collection_users`。

**验证:** 调用后 `collection_users` 中该 user_id 对应向量已更新。

---

### Step 9.2 - 创建召回函数
**做什么:** 在 `backend/apps/recommend/service.py` 添加：
- `recommend_personal(user_id, limit=20)`: 从 Qdrant 召回用户偏好相似商品
- `recommend_similar(product_id, limit=10, category_id=None)`: 从 Qdrant 召回商品向量相似商品

**验证:** `recommend_similar` 返回同品类相似商品列表；`recommend_personal` 对有行为用户返回个性化推荐。

---

### Step 9.3 - 创建推荐 Router 并注册
**做什么:** `backend/apps/recommend/router.py`: GET /recommend/personal（需认证）→ 返回猜你喜欢；GET /recommend/similar/{product_id}（公开）→ 返回看了又看。在 main.py 注册。

**验证:** GET /api/v1/recommend/similar/{product_id} → 200 推荐列表；GET /api/v1/recommend/personal 带token → 200 推荐列表。

---

## 第十阶段：前端脚手架

### Step 10.1 - 配置全局样式和布局
**做什么:**
- `frontend/app/globals.css`: 定义敦煌配色 CSS 变量
- `frontend/app/layout.tsx`: 根布局，包含 Header 和 Footer
- `frontend/app/page.tsx`: 首页框架

**验证:** 访问 localhost:3000 看到布局和样式。

---

### Step 10.2 - 创建基础 UI 组件
**做什么:** 创建 `frontend/components/ui/`: Button, Input, Card, Badge, Spinner。风格遵循敦煌配色。

**验证:** 组件可在其他页面正确引入和使用。

---

### Step 10.3 - 创建 Header 组件
**做什么:** `frontend/components/layout/Header.tsx`: Logo、导航（首页/商品/购物车/订单/猜你喜欢）、登录状态切换。

**验证:** Header 显示在所有页面；登录/登出状态正确切换。

---

### Step 10.4 - 创建 API 客户端和类型
**做什么:**
- `frontend/lib/api.ts`: 配置 baseURL（NEXT_PUBLIC_API_URL），封装 GET/POST/PUT/DELETE，自动附加 Authorization header
- `frontend/types/index.ts`: 定义 User, Product, CartItem, Order 等 TypeScript 类型，与后端 Pydantic model 对应

**验证:** API 请求发送到 localhost:8000；TypeScript 类型检查通过。

---

### Step 10.5 - 创建 Zustand Store
**做什么:** `frontend/store/index.ts`: authStore（user, token, login, logout）和 cartStore（items, addItem, removeItem, updateQuantity, totalPrice）。

**验证:** 登录后刷新页面 token 保持（存 localStorage）；购物车状态正确更新。

---

## 第十一阶段：前端商品页面

### Step 11.1 - 创建商品列表页
**做什么:** `frontend/app/(main)/products/page.tsx`: 分类侧边栏、商品网格、分页、搜索。调用 getProducts API。

**验证:** 分类筛选、关键词搜索、分页均正常工作。

---

### Step 11.2 - 创建商品详情页
**做什么:** `frontend/app/(main)/products/[id]/page.tsx`: 商品图片、价格、库存、描述、加购按钮、收藏按钮、自动上报 browse 行为、底部看了又看推荐。

**验证:** 页面显示完整信息；加购成功；收藏成功；看了又看正常显示。

---

### Step 11.3 - 创建商品卡片组件
**做什么:** `frontend/components/product/ProductCard.tsx`: 图片、名称、价格、点击跳转详情。

**验证:** 商品列表页正确渲染。

---

## 第十二阶段：前端购物流程

### Step 12.1 - 创建登录/注册页面
**做什么:**
- `frontend/app/(auth)/login/page.tsx`: 邮箱密码登录
- `frontend/app/(auth)/register/page.tsx`: 邮箱密码注册
- 登录成功后保存 token 到 localStorage 和 store

**验证:** 登录成功跳转首页并显示用户名；注册成功跳转登录页。

---

### Step 12.2 - 创建购物车页面
**做什么:** `frontend/app/(main)/cart/page.tsx`: 商品列表、数量修改、删除、清空、总价、结算按钮。

**验证:** 购物车显示正确；修改数量后总价更新；结算按钮跳转订单确认。

---

### Step 12.3 - 创建订单确认和列表
**做什么:**
- `frontend/app/(main)/orders/page.tsx`: 订单列表
- `frontend/app/(main)/orders/[id]/page.tsx`: 订单详情

**验证:** 订单列表和详情正确显示。

---

## 第十三阶段：前端推荐页面

### Step 13.1 - 创建猜你喜欢页面
**做什么:** `frontend/app/(main)/recommend/page.tsx`: 调用 GET /recommend/personal，未登录跳转登录页，展示推荐商品网格。

**验证:** 登录用户看到个性化推荐商品；未登录用户重定向到登录页。

---

### Step 13.2 - 在商品详情页集成看了又看
**做什么:** 在商品详情页底部调用 GET /recommend/similar/{product_id}，展示相似商品列表。

**验证:** 商品详情页底部显示看了又看推荐。

---

## 第十四阶段：联调验证

### Step 14.1 - 启动所有服务
**做什么:**
1. `docker compose up -d` 确认三容器 running
2. `cd backend && uvicorn main:app --reload --port 8000` 启动后端
3. `cd frontend && npm run dev` 启动前端

**验证:** localhost:8000/docs 可访问；localhost:3000 可访问。

---

### Step 14.2 - 完整购物流程测试
**做什么:** 注册 → 登录 → 浏览商品 → 加购 → 收藏 → 下单。

**验证:** 每步成功；数据库中数据正确。

---

### Step 14.3 - 推荐功能验证
**做什么:**
1. 用户产生浏览、加购、收藏、购买行为
2. 调用 update_user_vector 脚本更新用户向量
3. 访问猜你喜欢页面
4. 访问商品详情查看看了又看

**验证:** 猜你喜欢返回推荐商品（非已购买）；看了又看返回同品类相似商品。

---

## 关键文件路径

| 文件 | 作用 |
|------|------|
| `backend/main.py` | FastAPI 入口，所有 router 注册 |
| `backend/core/config.py` | 环境变量读取 |
| `backend/core/database.py` | MySQL 连接 |
| `backend/core/qdrant.py` | Qdrant 客户端 |
| `backend/core/security.py` | JWT 和密码加密 |
| `backend/apps/recommend/vector.py` | 向量生成和 Qdrant 操作核心 |
| `backend/apps/recommend/service.py` | 推荐召回逻辑 |
| `docker-compose.yml` | 本地基础设施 |
| `frontend/lib/api.ts` | 前端 API 客户端 |
| `frontend/store/index.ts` | 状态管理 |

---

## 阶段依赖顺序

```
Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5 → Phase 6 → Phase 7 → Phase 8 → Phase 9
                               (Phase 10-13 前端可并行)
                                                    ↓
                                          Phase 14 联调验证
```
