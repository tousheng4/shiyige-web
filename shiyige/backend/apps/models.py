"""统一导入所有模型，确保 SQLAlchemy 关系解析时所有类已加载"""
from apps.users.models import User
from apps.products.models import Category, Product, Favorite
from apps.cart.models import Cart, CartItem
from apps.orders.models import Order, OrderItem
from apps.recommend.models import UserBehavior
