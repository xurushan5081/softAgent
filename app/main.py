from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from .database import Base, SessionLocal, engine, get_db
from .models import Order
from .schemas import EventCreate, EventRead, OrderCreate, OrderDetail, OrderRead
from .services import (
    add_tracking_event,
    create_order,
    get_order_by_no,
    list_sample_order_nos,
    order_progress,
    seed_demo_orders,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="SOFTAGENT Logistics Tracking API", version="1.0.0")


@app.on_event("startup")
def startup_seed_demo_data() -> None:
    db = SessionLocal()
    try:
        seed_demo_orders(db)
    finally:
        db.close()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/prototype")
def prototype() -> FileResponse:
    file_path = Path(__file__).parent / "static" / "prototype.html"
    return FileResponse(file_path)


@app.get("/online-consult")
def online_consult() -> FileResponse:
    file_path = Path(__file__).parent / "static" / "online-consult.html"
    return FileResponse(file_path)


@app.get("/sample-orders")
def sample_orders(db: Session = Depends(get_db)) -> dict[str, list[str]]:
    return {"order_nos": list_sample_order_nos(db)}


@app.post("/orders", response_model=OrderRead, status_code=201)
def create_order_api(payload: OrderCreate, db: Session = Depends(get_db)) -> OrderRead:
    order = create_order(db, payload)
    return OrderRead.model_validate(order)


@app.get("/orders/{order_id}", response_model=OrderDetail)
def get_order_api(order_id: int, db: Session = Depends(get_db)) -> OrderDetail:
    order = (
        db.query(Order)
        .options(joinedload(Order.events))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="order not found")

    order.events = sorted(order.events, key=lambda item: item.event_time)
    return OrderDetail.model_validate(order)


@app.get("/orders/by-no/{order_no}", response_model=OrderDetail)
def get_order_by_no_api(order_no: str, db: Session = Depends(get_db)) -> OrderDetail:
    order = get_order_by_no(db, order_no)
    if not order:
        raise HTTPException(status_code=404, detail="order not found")

    db.refresh(order)
    order.events = sorted(order.events, key=lambda item: item.event_time)
    return OrderDetail.model_validate(order)


@app.post("/orders/{order_id}/events", response_model=EventRead, status_code=201)
def add_event_api(
    order_id: int,
    payload: EventCreate,
    db: Session = Depends(get_db),
) -> EventRead:
    order = (
        db.query(Order)
        .options(joinedload(Order.events))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="order not found")

    event = add_tracking_event(db, order, payload)
    return EventRead.model_validate(event)


@app.get("/orders/{order_id}/progress")
def get_progress_api(order_id: int, db: Session = Depends(get_db)) -> dict[str, str | int]:
    order = (
        db.query(Order)
        .options(joinedload(Order.events))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="order not found")

    return order_progress(order)


def create_test_app(db_url: str) -> FastAPI:
    """Build an app with an isolated database for test usage."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    test_engine = create_engine(db_url, connect_args={"check_same_thread": False})
    TestSessionLocal = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=test_engine)

    test_app = FastAPI(title="SOFTAGENT Logistics Tracking API Test")

    def get_test_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    @test_app.get("/health")
    def health_test() -> dict[str, str]:
        return {"status": "ok"}

    @test_app.post("/orders", response_model=OrderRead, status_code=201)
    def create_order_test(payload: OrderCreate, db: Session = Depends(get_test_db)) -> OrderRead:
        order = create_order(db, payload)
        return OrderRead.model_validate(order)

    @test_app.get("/sample-orders")
    def sample_orders_test(db: Session = Depends(get_test_db)) -> dict[str, list[str]]:
        return {"order_nos": list_sample_order_nos(db)}

    @test_app.get("/orders/{order_id}", response_model=OrderDetail)
    def get_order_test(order_id: int, db: Session = Depends(get_test_db)) -> OrderDetail:
        order = (
            db.query(Order)
            .options(joinedload(Order.events))
            .filter(Order.id == order_id)
            .first()
        )
        if not order:
            raise HTTPException(status_code=404, detail="order not found")

        order.events = sorted(order.events, key=lambda item: item.event_time)
        return OrderDetail.model_validate(order)

    @test_app.get("/orders/by-no/{order_no}", response_model=OrderDetail)
    def get_order_by_no_test(order_no: str, db: Session = Depends(get_test_db)) -> OrderDetail:
        order = get_order_by_no(db, order_no)
        if not order:
            raise HTTPException(status_code=404, detail="order not found")

        db.refresh(order)
        order.events = sorted(order.events, key=lambda item: item.event_time)
        return OrderDetail.model_validate(order)

    @test_app.post("/orders/{order_id}/events", response_model=EventRead, status_code=201)
    def add_event_test(
        order_id: int,
        payload: EventCreate,
        db: Session = Depends(get_test_db),
    ) -> EventRead:
        order = (
            db.query(Order)
            .options(joinedload(Order.events))
            .filter(Order.id == order_id)
            .first()
        )
        if not order:
            raise HTTPException(status_code=404, detail="order not found")

        event = add_tracking_event(db, order, payload)
        return EventRead.model_validate(event)

    @test_app.get("/orders/{order_id}/progress")
    def get_progress_test(order_id: int, db: Session = Depends(get_test_db)) -> dict[str, str | int]:
        order = (
            db.query(Order)
            .options(joinedload(Order.events))
            .filter(Order.id == order_id)
            .first()
        )
        if not order:
            raise HTTPException(status_code=404, detail="order not found")

        return order_progress(order)

    return test_app
