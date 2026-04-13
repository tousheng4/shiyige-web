import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import ForeignKey, Index
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from apps.schemas.base import Base, GUID, DateTimeUTC
from apps.users.models import User
from apps.products.models import Product


class BehaviorType(str, PyEnum):
    BROWSE = "browse"
    CART = "cart"
    FAVORITE = "favorite"
    PURCHASE = "purchase"


class UserBehavior(Base):
    __tablename__ = "user_behaviors"
    __table_args__ = (
        Index("ix_user_behavior_user_created", "user_id", "created_at"),
        Index("ix_user_behavior_product_id", "product_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id"), nullable=False)
    product_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("products.id"), nullable=False)
    behavior_type: Mapped[BehaviorType] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTimeUTC(), nullable=False, default=datetime.utcnow)

    user: Mapped["User"] = relationship("User")
    product: Mapped["Product"] = relationship("Product")
