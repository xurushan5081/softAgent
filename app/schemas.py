from datetime import datetime

from pydantic import BaseModel, Field

from .models import TrackingStage


class OrderCreate(BaseModel):
    order_no: str = Field(min_length=1, max_length=64)
    sender_name: str = Field(min_length=1, max_length=128)
    receiver_name: str = Field(min_length=1, max_length=128)


class EventCreate(BaseModel):
    stage: TrackingStage
    location: str = Field(min_length=1, max_length=128)
    operator: str = Field(min_length=1, max_length=128)
    note: str = Field(default="", max_length=512)
    event_time: datetime


class EventRead(BaseModel):
    id: int
    stage: TrackingStage
    location: str
    operator: str
    note: str
    event_time: datetime

    class Config:
        from_attributes = True


class OrderRead(BaseModel):
    id: int
    order_no: str
    sender_name: str
    receiver_name: str
    created_at: datetime

    class Config:
        from_attributes = True


class OrderDetail(OrderRead):
    events: list[EventRead]
