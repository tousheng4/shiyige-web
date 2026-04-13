from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from apps.recommend.models import BehaviorType


class BehaviorCreate(BaseModel):
    product_id: UUID
    behavior_type: BehaviorType


class BehaviorResponse(BaseModel):
    id: UUID
    product_id: UUID
    behavior_type: BehaviorType
    created_at: datetime

    model_config = {"from_attributes": True}
