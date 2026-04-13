import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, TypeDecorator
from sqlalchemy.dialects.mysql import CHAR
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class GUID(TypeDecorator[uuid.UUID]):
    impl = CHAR(36)
    cache_ok = True

    def process_bind_param(self, value: uuid.UUID | None, dialect) -> str | None:
        if value is None:
            return None
        return str(value)

    def process_result_value(self, value: str | None, dialect) -> uuid.UUID | None:
        if value is None:
            return None
        return uuid.UUID(value)


class DateTimeUTC(TypeDecorator[datetime]):
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        return value

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        return value
