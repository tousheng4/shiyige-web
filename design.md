# 古风文化商品智能推荐购物平台 设计文档

## 1. 项目整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                        前端 (Next.js)                        │
│                   localhost:3000                            │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTP / REST
┌─────────────────────────▼───────────────────────────────────┐
│                      API Gateway                              │
│                  localhost:8000/api/v1                       │
└─┬───────────┬───────────┬───────────┬───────────┬───────────┘
  │           │           │           │           │
  ▼           ▼           ▼           ▼           ▼
 Users     Products     Cart      Orders     Recommend
 Module    Module      Module     Module      Module
  │           │           │           │           │
  └───────────┴───────────┴───────────┴───────────┘
                        │
              ┌─────────▼─────────┐
              │    Service Layer   │
              │  (Business Logic)  │
              └─────────┬─────────┘
                        │
     ┌──────────────────┼──────────────────┐
     ▼                  ▼                  ▼
 MySQL              Qdrant              Redis
 (结构化数据)       (向量数据)          (缓存/Session)
```

**本地开发依赖：**
- MySQL 8.0+
- Qdrant 1.7+
- Redis 7+
- Python 3.11+
- Node.js 18+

**通过 Docker Compose 一键启动所有基础设施。**

---

## 2. 项目目录结构

```
shangguji/
├── frontend/                     # Next.js 前端项目
│   ├── app/                     # App Router 页面
│   │   ├── (auth)/             # 认证相关页面（分组路由，无 layout 包裹）
│   │   │   ├── login/
│   │   │   └── register/
│   │   ├── (main)/             # 主站页面
│   │   │   ├── page.tsx       # 首页
│   │   │   ├── products/
│   │   │   │   ├── page.tsx   # 商品列表
│   │   │   │   └── [id]/      # 商品详情
│   │   │   │       └── page.tsx
│   │   │   ├── cart/
│   │   │   ├── orders/
│   │   │   ├── recommend/     # 猜你喜欢
│   │   │   └── profile/
│   │   ├── layout.tsx
│   │   └── globals.css
│   ├── components/             # React 组件
│   │   ├── ui/                # 基础 UI 组件（按钮、卡片、输入框等）
│   │   ├── product/           # 商品相关组件
│   │   ├── cart/              # 购物车组件
│   │   ├── order/             # 订单组件
│   │   └── recommend/         # 推荐相关组件
│   ├── lib/                   # 工具函数和 API 客户端
│   │   ├── api.ts             # API 请求封装
│   │   ├── auth.ts            # 认证工具
│   │   └── utils.ts           # 通用工具
│   ├── hooks/                 # 自定义 React Hooks
│   │   ├── useAuth.ts
│   │   ├── useCart.ts
│   │   └── useRecommend.ts
│   ├── store/                 # 状态管理
│   │   └── index.ts           # Zustand store
│   ├── types/                 # TypeScript 类型定义
│   │   └── index.ts
│   ├── package.json
│   ├── next.config.js
│   └── tsconfig.json
│
├── backend/                    # Python 后端项目
│   ├── apps/                  # 业务模块（按功能划分）
│   │   ├── users/             # 用户模块
│   │   │   ├── __init__.py
│   │   │   ├── router.py      # API 路由
│   │   │   ├── schemas.py     # Pydantic 请求/响应模型
│   │   │   ├── service.py     # 业务逻辑
│   │   │   └── models.py      # SQLAlchemy 模型
│   │   ├── products/          # 商品模块
│   │   │   ├── __init__.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   ├── service.py
│   │   │   └── models.py
│   │   ├── cart/              # 购物车模块
│   │   ├── orders/            # 订单模块
│   │   └── recommend/         # 推荐模块（核心）
│   │       ├── __init__.py
│   │       ├── router.py
│   │       ├── schemas.py
│   │       ├── service.py     # 推荐召回逻辑
│   │       └── vector.py      # 向量操作（Embedding 生成、Qdrant 交互）
│   ├── core/                  # 核心配置
│   │   ├── __init__.py
│   │   ├── config.py          # 配置管理（环境变量读取）
│   │   ├── database.py        # 数据库连接
│   │   ├── security.py        # JWT、密码加密
│   │   ├── qdrant.py          # Qdrant 客户端初始化
│   │   └── errors.py          # 统一异常处理
│   ├── schemas/               # 共享 Pydantic 模型
│   │   └── base.py
│   ├── scripts/               # 工具脚本
│   │   ├── init_db.py         # 数据库初始化
│   │   ├── seed_data.py       # 种子数据
│   │   └── rebuild_vectors.py  # 重建商品向量
│   ├── tests/                 # 测试
│   │   ├── conftest.py
│   │   ├── test_users/
│   │   ├── test_products/
│   │   └── test_recommend/
│   ├── pyproject.toml
│   └── main.py                # FastAPI 入口
│
├── docker-compose.yml          # 本地开发环境
├── .env.example                # 环境变量示例
└── README.md
```

---

## 3. 核心模块划分

### 3.1 模块职责

| 模块 | 职责 | 暴露的 API |
|------|------|-----------|
| **users** | 注册、登录、认证、用户信息 | `POST /auth/register`, `POST /auth/login`, `GET /users/me` |
| **products** | 商品 CRUD、分类、搜索 | `GET /products`, `GET /products/{id}`, `GET /categories` |
| **cart** | 购物车管理 | `GET /cart`, `POST /cart/items`, `PUT /cart/items/{id}`, `DELETE /cart/items/{id}` |
| **orders** | 订单创建、查询 | `POST /orders`, `GET /orders`, `GET /orders/{id}` |
| **recommend** | 行为上报、推荐召回 | `POST /behaviors`, `GET /recommend/personal`, `GET /recommend/similar/{product_id}` |

### 3.2 模块边界

- **API 层（router）**：只做请求路由、参数校验、调用 service、返回响应。**不做业务逻辑。**
- **Service 层（service）**：封装业务逻辑，调用 models / repositories 操作数据库。**一个 service 对应一个业务场景。**
- **Model 层（models）**：SQLAlchemy 模型定义，对应数据库表。**只做数据映射，不做业务。**

```
请求 → Router → Schema 校验 → Service（业务逻辑）→ Model（数据操作）→ DB
                                                    ↓
                                                 Qdrant（向量操作）
```

---

## 4. 数据模型设计

### 4.1 ER 图（概念模型）

```
User 1 ─────< Cart (1:1)
 │              │
 │              └────< CartItem (N:1) >──── Product
 │                                    (N:1)      │
 │                                                   │
User 1 ─────< Order (1:N)                           │
 │              │                                   │
 │              └────< OrderItem (N:1) >──── Product
 │                                                   │
User 1 ─────< Favorite (N:1) >──── Product           │
 │                                                   │
User 1 ─────< UserBehavior (N:1) >──── Product ─────┘
```

### 4.2 数据库表结构

#### users
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| email | VARCHAR(255) | UNIQUE, NOT NULL | 邮箱 |
| password_hash | VARCHAR(255) | NOT NULL | 密码哈希 |
| nickname | VARCHAR(100) | | 昵称 |
| created_at | TIMESTAMP | DEFAULT now() | 创建时间 |
| updated_at | TIMESTAMP | | 更新时间 |

#### categories
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| name | VARCHAR(100) | NOT NULL | 分类名 |
| parent_id | UUID | FK(categories.id), NULL | 父分类，支持二级分类 |
| created_at | TIMESTAMP | DEFAULT now() | 创建时间 |

#### products
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| name | VARCHAR(255) | NOT NULL | 商品名称 |
| description | TEXT | | 商品描述 |
| category_id | UUID | FK(categories.id) | 所属分类 |
| price | DECIMAL(10,2) | NOT NULL | 价格 |
| stock | INT | DEFAULT 0 | 库存 |
| images | JSON | | 商品图片 URL 列表 |
| tags | JSON | | 标签列表（用于向量生成） |
| is_active | BOOLEAN | DEFAULT true | 是否上架 |
| created_at | TIMESTAMP | DEFAULT now() | 创建时间 |
| updated_at | TIMESTAMP | | 更新时间 |

#### carts
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| user_id | UUID | FK(users.id), UNIQUE | 所属用户 |
| created_at | TIMESTAMP | DEFAULT now() | 创建时间 |
| updated_at | TIMESTAMP | | 更新时间 |

#### cart_items
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| cart_id | UUID | FK(carts.id) | 所属购物车 |
| product_id | UUID | FK(products.id) | 商品 |
| quantity | INT | DEFAULT 1, NOT NULL | 数量 |

#### orders
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| user_id | UUID | FK(users.id) | 所属用户 |
| status | ENUM | DEFAULT 'pending' | 状态：pending/paid/shipped/delivered/cancelled |
| total_price | DECIMAL(10,2) | NOT NULL | 订单总金额 |
| shipping_name | VARCHAR(100) | | 收货人姓名 |
| shipping_phone | VARCHAR(20) | | 收货人电话 |
| shipping_address | TEXT | | 收货地址 |
| created_at | TIMESTAMP | DEFAULT now() | 创建时间 |
| updated_at | TIMESTAMP | | 更新时间 |

#### order_items
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| order_id | UUID | FK(orders.id) | 所属订单 |
| product_id | UUID | FK(products.id) | 商品 |
| quantity | INT | NOT NULL | 数量 |
| price | DECIMAL(10,2) | NOT NULL | 下单时价格 |

#### favorites
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| user_id | UUID | FK(users.id) | 所属用户 |
| product_id | UUID | FK(products.id) | 商品 |
| created_at | TIMESTAMP | DEFAULT now() | 收藏时间 |

**唯一约束：(user_id, product_id)**

#### user_behaviors
| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| user_id | UUID | FK(users.id) | 用户 |
| product_id | UUID | FK(products.id) | 商品 |
| behavior_type | ENUM | NOT NULL | browse / cart / favorite / purchase |
| created_at | TIMESTAMP | DEFAULT now() | 行为时间 |

**索引：** `(user_id, created_at)`, `(product_id)`

### 4.3 Qdrant Collection 设计

#### collection_products（商品向量）
```
Collection: collection_products
Vector size: 1536 (text-embedding-3-small) 或 768 (text-embedding-ada-002)
Distance: Cosine

Payload fields:
  - product_id: UUID
  - category_id: UUID
  - name: string
  - tags: array[string]
```

#### collection_users（用户偏好向量）
```
Collection: collection_users
Vector size: 1536
Distance: Cosine

Payload fields:
  - user_id: UUID
```

**用户向量更新策略：**
- 定期批量更新（非实时）
- 基于用户最近 N 条行为记录，聚合生成偏好向量
- 权重：purchase=1.0, favorite=0.7, cart=0.5, browse=0.2

---

## 5. API 设计概要

### 5.1 认证
```
POST /api/v1/auth/register
  Body: { email, password, nickname }
  Response: { user, access_token }

POST /api/v1/auth/login
  Body: { email, password }
  Response: { user, access_token }
```

### 5.2 商品
```
GET /api/v1/products?category=&keyword=&page=&size=
  Response: { items: Product[], total, page, size }

GET /api/v1/products/{id}
  Response: Product

GET /api/v1/categories
  Response: Category[]（树形结构）
```

### 5.3 购物车
```
GET /api/v1/cart
  Response: { cart: Cart, items: CartItem[] }

POST /api/v1/cart/items
  Body: { product_id, quantity }
  Response: CartItem

PUT /api/v1/cart/items/{id}
  Body: { quantity }
  Response: CartItem

DELETE /api/v1/cart/items/{id}
  Response: 204
```

### 5.4 订单
```
POST /api/v1/orders
  Body: { shipping_name, shipping_phone, shipping_address }
  Response: Order（从购物车读取商品生成订单）

GET /api/v1/orders
  Response: Order[]

GET /api/v1/orders/{id}
  Response: Order（包含 OrderItem 列表）
```

### 5.5 推荐
```
POST /api/v1/behaviors
  Body: { product_id, behavior_type: "browse" | "cart" | "favorite" | "purchase" }
  Response: 201

GET /api/v1/recommend/personal
  Header: Authorization: Bearer <token>
  Response: Product[]（猜你喜欢，召回 N 条）

GET /api/v1/recommend/similar/{product_id}
  Response: Product[]（看了又看，召回 N 条）
```

---

## 6. 代码规范

### 6.1 后端（Python）

**框架：** FastAPI + SQLAlchemy 2.0 + Pydantic v2

**命名规范：**
- 模块名：`snake_case`（如 `user_behaviors`）
- 类名：`PascalCase`（如 `UserBehavior`）
- 函数名：`snake_case`
- 常量：`UPPER_SNAKE_CASE`

**目录规范：**
- 一个业务模块一个目录（`apps/xxx/`）
- 每个模块包含：`router.py`, `schemas.py`, `service.py`, `models.py`
- 避免模块间循环依赖，通过 `core/` 共享配置

**API 规范：**
- RESTful 风格
- 统一前缀 `/api/v1/`
- 认证：`Authorization: Bearer <JWT>`
- 错误响应：统一 JSON `{ "detail": "错误描述" }`

**数据库规范：**
- 所有表必须有 `id`（UUID 主键）、`created_at`、`updated_at`
- 敏感字段（如 password）必须加密存储
- 使用 Alembic 做数据库迁移

### 6.2 前端（Next.js / React）

**框架：** Next.js 14+ (App Router) + TypeScript + TailwindCSS

**组件规范：**
- 页面组件：`page.tsx`，放在 `app/` 对应路由下
- 业务组件：放在 `components/` 下，按功能分组
- UI 基础组件：放在 `components/ui/`
- 组件文件：`PascalCase.tsx`（如 `ProductCard.tsx`）

**状态管理：**
- 客户端状态：Zustand
- 服务端状态：React Query / SWR
- 表单状态：React Hook Form

**API 调用：**
- 统一通过 `lib/api.ts` 封装
- 类型定义放在 `types/index.ts`

**样式规范：**
- 使用 TailwindCSS 原子化样式
- 颜色、字体等通过 CSS 变量从 `globals.css` 统一管理
- 遵循敦煌配色设计规范

---

## 7. 本地开发环境

### 7.1 Docker Compose 启动基础设施

```yaml
# docker-compose.yml
services:
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_DATABASE: shangguji
      MYSQL_USER: shangguji
      MYSQL_PASSWORD: shangguji_local
      MYSQL_ROOT_PASSWORD: root_local
    ports:
      - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql

  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - qdrant_data:/qdrant/storage

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  mysql_data
  qdrant_data
  redis_data
```

### 7.2 环境变量配置

```bash
# .env.example（复制到 .env 后修改）

# 数据库
DATABASE_URL=mysql+aiomysql://shangguji:shangguji_local@localhost:3306/shangguji

# Redis
REDIS_URL=redis://localhost:6379/0

# Qdrant
QDRANT_URL=http://localhost:6333

# JWT
JWT_SECRET=your-secret-key-change-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# Embedding（可选自托管模型，或使用 OpenAI）
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIM=1536

# OpenAI（如果使用 OpenAI API）
OPENAI_API_KEY=sk-...
```

### 7.3 启动流程

```bash
# 1. 克隆项目
git clone <repo>
cd shangguji

# 2. 启动基础设施
docker compose up -d

# 3. 安装后端依赖
cd backend
pip install -e .
python scripts/init_db.py        # 初始化数据库表
python scripts/seed_data.py       # 导入种子数据
python scripts/rebuild_vectors.py # 生成商品向量入库 Qdrant

# 4. 启动后端
uvicorn main:app --reload --port 8000

# 5. 安装前端依赖（新终端）
cd frontend
npm install
npm run dev

# 6. 访问 http://localhost:3000
```

---

## 8. 部署准备（后期）

当前架构天然支持容器化部署，迁移到云端时：

| 组件 | 本地 | 后期可选方案 |
|------|------|------------|
| 前端 | `npm run dev` | Vercel / Cloudflare Pages |
| 后端 | `uvicorn` | Docker → ECS / Cloud Run / Railway |
| MySQL | Docker | Cloud SQL (GCP) / RDS (AWS) / PlanetScale |
| Qdrant | Docker | Qdrant Cloud / 自托管 K8s |
| Redis | Docker | Redis Cloud / Memorystore (GCP) |

**关键注意事项：**
- JWT `JWT_SECRET` 必须替换为云端密钥管理服务（Secrets Manager）
- 数据库密码存放在环境变量或密钥管理服务中
- Qdrant 向量数据可按需扩容 Collection
- 前端通过环境变量 `NEXT_PUBLIC_API_URL` 配置后端地址

---

*文档版本：v1.0*
*创建日期：2026-04-12*
