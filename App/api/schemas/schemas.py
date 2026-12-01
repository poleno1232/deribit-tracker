from datetime import datetime, timezone
from typing import Generic, TypeVar

import math
from pydantic import AfterValidator, BaseModel, ConfigDict, computed_field
from typing import Annotated


T = TypeVar("T")

def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


UtcDatetime = Annotated[datetime, AfterValidator(ensure_utc)]

class TickerResponse(BaseModel):
    id: int
    name: str
    price: float
    timestamp: UtcDatetime

    model_config = ConfigDict(from_attributes=True)

class TickerPriceResponse(BaseModel):
    price: float

    model_config = ConfigDict(from_attributes=True)

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int

    @computed_field
    @property
    def pages(self) -> int:
        return math.ceil(self.total / self.size) if self.total > 0 else 0