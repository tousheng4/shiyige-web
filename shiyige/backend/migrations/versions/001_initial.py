"""initial migration - create all tables

Revision ID: 001_initial
Revises:
Create Date: 2026-04-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # categories (树形自引用分类)
    op.create_table(
        'categories',
        sa.Column('id', sa.CHAR(36), primary_key=True, nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('parent_id', sa.CHAR(36), sa.ForeignKey('categories.id'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # users
    op.create_table(
        'users',
        sa.Column('id', sa.CHAR(36), primary_key=True, nullable=False),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('nickname', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True, onupdate=sa.func.now()),
    )
    op.create_index('ix_users_email', 'users', ['email'])

    # products
    op.create_table(
        'products',
        sa.Column('id', sa.CHAR(36), primary_key=True, nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('category_id', sa.CHAR(36), sa.ForeignKey('categories.id'), nullable=True),
        sa.Column('price', sa.DECIMAL(10, 2), nullable=False),
        sa.Column('stock', sa.Integer, nullable=False, server_default='0'),
        sa.Column('images', sa.JSON, nullable=True),
        sa.Column('tags', sa.JSON, nullable=True),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True, onupdate=sa.func.now()),
    )

    # favorites
    op.create_table(
        'favorites',
        sa.Column('id', sa.CHAR(36), primary_key=True, nullable=False),
        sa.Column('user_id', sa.CHAR(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('product_id', sa.CHAR(36), sa.ForeignKey('products.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('user_id', 'product_id', name='uq_favorite_user_product'),
    )
    op.create_index('ix_favorite_user_id', 'favorites', ['user_id'])

    # carts
    op.create_table(
        'carts',
        sa.Column('id', sa.CHAR(36), primary_key=True, nullable=False),
        sa.Column('user_id', sa.CHAR(36), sa.ForeignKey('users.id'), nullable=False, unique=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True, onupdate=sa.func.now()),
    )

    # cart_items
    op.create_table(
        'cart_items',
        sa.Column('id', sa.CHAR(36), primary_key=True, nullable=False),
        sa.Column('cart_id', sa.CHAR(36), sa.ForeignKey('carts.id'), nullable=False),
        sa.Column('product_id', sa.CHAR(36), sa.ForeignKey('products.id'), nullable=False),
        sa.Column('quantity', sa.Integer, nullable=False, server_default='1'),
    )

    # orders
    op.create_table(
        'orders',
        sa.Column('id', sa.CHAR(36), primary_key=True, nullable=False),
        sa.Column('user_id', sa.CHAR(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('status', sa.Enum('pending', 'paid', 'shipped', 'delivered', 'cancelled', name='orderstatus'), nullable=False, server_default='pending'),
        sa.Column('total_price', sa.DECIMAL(10, 2), nullable=False),
        sa.Column('shipping_name', sa.String(100), nullable=True),
        sa.Column('shipping_phone', sa.String(20), nullable=True),
        sa.Column('shipping_address', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True, onupdate=sa.func.now()),
    )
    op.create_index('ix_order_user_id', 'orders', ['user_id'])

    # order_items
    op.create_table(
        'order_items',
        sa.Column('id', sa.CHAR(36), primary_key=True, nullable=False),
        sa.Column('order_id', sa.CHAR(36), sa.ForeignKey('orders.id'), nullable=False),
        sa.Column('product_id', sa.CHAR(36), sa.ForeignKey('products.id'), nullable=False),
        sa.Column('quantity', sa.Integer, nullable=False),
        sa.Column('price', sa.DECIMAL(10, 2), nullable=False),
    )

    # user_behaviors
    op.create_table(
        'user_behaviors',
        sa.Column('id', sa.CHAR(36), primary_key=True, nullable=False),
        sa.Column('user_id', sa.CHAR(36), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('product_id', sa.CHAR(36), sa.ForeignKey('products.id'), nullable=False),
        sa.Column('behavior_type', sa.Enum('browse', 'cart', 'favorite', 'purchase', name='behaviortype'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_user_behavior_user_created', 'user_behaviors', ['user_id', 'created_at'])
    op.create_index('ix_user_behavior_product_id', 'user_behaviors', ['product_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_user_behavior_product_id', table_name='user_behaviors')
    op.drop_index('ix_user_behavior_user_created', table_name='user_behaviors')
    op.drop_table('user_behaviors')
    op.drop_table('order_items')
    op.drop_index('ix_order_user_id', table_name='orders')
    op.drop_table('orders')
    op.drop_table('cart_items')
    op.drop_table('carts')
    op.drop_index('ix_favorite_user_id', table_name='favorites')
    op.drop_table('favorites')
    op.drop_table('products')
    op.drop_index('ix_users_email', table_name='users')
    op.drop_table('users')
    op.drop_table('categories')
