from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class TrackingStage(StrEnum):
    PICKUP = "pickup"
    HUB_TRANSFER = "hub_transfer"
    LINEHAUL = "linehaul"
    LAST_MILE = "last_mile"
    SIGNED = "signed"


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    order_no: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    sender_name: Mapped[str] = mapped_column(String(128))
    receiver_name: Mapped[str] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    events: Mapped[list["TrackingEvent"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class TrackingEvent(Base):
    __tablename__ = "tracking_events"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    stage: Mapped[TrackingStage] = mapped_column(Enum(TrackingStage), index=True)
    location: Mapped[str] = mapped_column(String(128))
    operator: Mapped[str] = mapped_column(String(128))
    note: Mapped[str] = mapped_column(String(512), default="")
    event_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    order: Mapped[Order] = relationship(back_populates="events")
