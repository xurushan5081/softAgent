from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Order, TrackingEvent, TrackingStage
from .schemas import EventCreate, OrderCreate


STAGE_SEQUENCE = [
    TrackingStage.PICKUP,
    TrackingStage.HUB_TRANSFER,
    TrackingStage.LINEHAUL,
    TrackingStage.LAST_MILE,
    TrackingStage.SIGNED,
]

DEMO_ORDER_NOS = [
    "YD20260803001",
    "YD20260803002",
    "YD20260803003",
    "YD20260803004",
    "YD20260803005",
]


def create_order(db: Session, payload: OrderCreate) -> Order:
    existing = db.scalar(select(Order).where(Order.order_no == payload.order_no))
    if existing:
        raise HTTPException(status_code=409, detail="order_no already exists")

    order = Order(
        order_no=payload.order_no,
        sender_name=payload.sender_name,
        receiver_name=payload.receiver_name,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def get_order_by_id(db: Session, order_id: int) -> Order | None:
    return db.get(Order, order_id)


def get_order_by_no(db: Session, order_no: str) -> Order | None:
    return db.scalar(select(Order).where(Order.order_no == order_no))


def add_tracking_event(db: Session, order: Order, payload: EventCreate) -> TrackingEvent:
    events = sorted(order.events, key=lambda item: item.event_time)

    if events:
        last_event = events[-1]
        if payload.event_time <= last_event.event_time:
            raise HTTPException(
                status_code=400,
                detail="event_time must be greater than the previous event_time",
            )

        expected_stage = _next_stage(last_event.stage)
        if payload.stage != expected_stage:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"invalid stage transition: {last_event.stage.value} -> "
                    f"{payload.stage.value}, expected {expected_stage.value}"
                ),
            )
    else:
        if payload.stage != TrackingStage.PICKUP:
            raise HTTPException(
                status_code=400,
                detail="first tracking event must be pickup",
            )

    event = TrackingEvent(
        order_id=order.id,
        stage=payload.stage,
        location=payload.location,
        operator=payload.operator,
        note=payload.note,
        event_time=payload.event_time,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    db.refresh(order)
    return event


def _next_stage(current: TrackingStage) -> TrackingStage:
    idx = STAGE_SEQUENCE.index(current)
    if idx == len(STAGE_SEQUENCE) - 1:
        raise HTTPException(status_code=400, detail="signed order is already completed")
    return STAGE_SEQUENCE[idx + 1]


def order_progress(order: Order) -> dict[str, str | int]:
    events = sorted(order.events, key=lambda item: item.event_time)
    if not events:
        return {"status": "pending_pickup", "progress": 0}

    current_stage = events[-1].stage
    progress = int((STAGE_SEQUENCE.index(current_stage) + 1) / len(STAGE_SEQUENCE) * 100)
    status = "completed" if current_stage == TrackingStage.SIGNED else current_stage.value
    return {"status": status, "progress": progress}


def utc_now() -> datetime:
    return datetime.utcnow()


def seed_demo_orders(db: Session) -> None:
    """Seed demo orders according to README-defined sample depth."""

    base_time = datetime(2026, 8, 3, 8, 0, 0)
    demo_orders = [
        {
            "order_no": DEMO_ORDER_NOS[0],
            "sender_name": "上海虹桥仓",
            "receiver_name": "广州天河店",
            "route": ["上海虹桥仓", "上海青浦分拨", "武汉干线中心", "广州天河站", "广州天河店"],
            "notes": [
                "快件已揽收，准备发往分拨中心。",
                "快件到达分拨中心，已完成分拣。",
                "快件发往广州干线，运输途中。",
                "快件已到达广州天河站，配送员分派中。",
                "快件已签收，感谢使用 SOFTAGENT 物流服务。",
            ],
        },
        {
            "order_no": DEMO_ORDER_NOS[1],
            "sender_name": "深圳龙岗仓",
            "receiver_name": "杭州余杭店",
            "route": ["深圳龙岗仓", "深圳平湖分拨", "南昌干线中心", "杭州余杭站", "杭州余杭店"],
            "notes": [
                "揽件完成，等待转运车发车。",
                "分拨中心已扫描入库，发往干线。",
                "干线运输顺利，预计明日到站。",
                "已转末端网点，配送中。",
                "客户本人签收，服务完成。",
            ],
        },
        {
            "order_no": DEMO_ORDER_NOS[2],
            "sender_name": "北京通州仓",
            "receiver_name": "成都高新区店",
            "route": ["北京通州仓", "北京顺义分拨", "西安干线中心", "成都双流站", "成都高新区店"],
            "notes": [
                "包裹已成功揽件。",
                "包裹完成分拣并离开分拨中心。",
                "包裹干线运输中。",
            ],
            "max_stage_index": 2,
        },
        {
            "order_no": DEMO_ORDER_NOS[3],
            "sender_name": "苏州园区仓",
            "receiver_name": "郑州金水店",
            "route": ["苏州园区仓", "苏州吴中分拨", "徐州干线中心", "郑州金水站", "郑州金水店"],
            "notes": [
                "快件揽收完成。",
                "快件在分拨中心处理中。",
            ],
            "max_stage_index": 1,
        },
        {
            "order_no": DEMO_ORDER_NOS[4],
            "sender_name": "重庆江北仓",
            "receiver_name": "昆明官渡店",
            "route": ["重庆江北仓", "重庆巴南分拨", "贵阳干线中心", "昆明官渡站", "昆明官渡店"],
            "notes": [
                "快件已揽收。",
            ],
            "max_stage_index": 0,
        },
    ]

    for order_idx, item in enumerate(demo_orders):
        existing_order = get_order_by_no(db, item["order_no"])
        if existing_order:
            db.query(TrackingEvent).filter(TrackingEvent.order_id == existing_order.id).delete()
            db.delete(existing_order)
            db.commit()

        order = create_order(
            db,
            OrderCreate(
                order_no=item["order_no"],
                sender_name=item["sender_name"],
                receiver_name=item["receiver_name"],
            ),
        )

        stage_time = base_time + timedelta(hours=order_idx * 2)
        max_stage_index = item.get("max_stage_index", len(STAGE_SEQUENCE) - 1)
        stage_sequence = STAGE_SEQUENCE[: max_stage_index + 1]
        for stage_idx, stage in enumerate(stage_sequence):
            add_tracking_event(
                db,
                order,
                EventCreate(
                    stage=stage,
                    location=item["route"][stage_idx],
                    operator="system-seed",
                    note=item["notes"][stage_idx],
                    event_time=stage_time + timedelta(hours=stage_idx + 1),
                ),
            )


def list_sample_order_nos(db: Session) -> list[str]:
    found = set(
        db.scalars(select(Order.order_no).where(Order.order_no.in_(DEMO_ORDER_NOS))).all()
    )
    return [order_no for order_no in DEMO_ORDER_NOS if order_no in found]
