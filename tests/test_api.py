from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import create_test_app
from app.models import TrackingEvent
from app.services import seed_demo_orders


def _base_time() -> datetime:
    return datetime(2026, 8, 3, 9, 0, 0)


def _create_order(client: TestClient) -> int:
    response = client.post(
        "/orders",
        json={
            "order_no": "SO-20260803-001",
            "sender_name": "上海仓A",
            "receiver_name": "广州门店B",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_happy_path_full_timeline(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'test_happy.db'}"
    client = TestClient(create_test_app(db_url))

    order_id = _create_order(client)

    stages = ["pickup", "hub_transfer", "linehaul", "last_mile", "signed"]
    base = _base_time()
    for idx, stage in enumerate(stages):
        res = client.post(
            f"/orders/{order_id}/events",
            json={
                "stage": stage,
                "location": f"节点-{idx + 1}",
                "operator": "ops-user",
                "note": "ok",
                "event_time": (base + timedelta(hours=idx + 1)).isoformat(),
            },
        )
        assert res.status_code == 201

    detail = client.get(f"/orders/{order_id}")
    assert detail.status_code == 200
    assert len(detail.json()["events"]) == 5

    progress = client.get(f"/orders/{order_id}/progress")
    assert progress.status_code == 200
    assert progress.json()["status"] == "completed"
    assert progress.json()["progress"] == 100


def test_reject_skip_stage(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'test_skip.db'}"
    client = TestClient(create_test_app(db_url))

    order_id = _create_order(client)
    base = _base_time()

    pickup = client.post(
        f"/orders/{order_id}/events",
        json={
            "stage": "pickup",
            "location": "上海",
            "operator": "user1",
            "note": "start",
            "event_time": (base + timedelta(hours=1)).isoformat(),
        },
    )
    assert pickup.status_code == 201

    invalid = client.post(
        f"/orders/{order_id}/events",
        json={
            "stage": "linehaul",
            "location": "干线中心",
            "operator": "user2",
            "note": "skip",
            "event_time": (base + timedelta(hours=2)).isoformat(),
        },
    )
    assert invalid.status_code == 400
    assert "invalid stage transition" in invalid.json()["detail"]


def test_reject_event_after_signed(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'test_signed.db'}"
    client = TestClient(create_test_app(db_url))

    order_id = _create_order(client)
    base = _base_time()

    stages = ["pickup", "hub_transfer", "linehaul", "last_mile", "signed"]
    for idx, stage in enumerate(stages):
        res = client.post(
            f"/orders/{order_id}/events",
            json={
                "stage": stage,
                "location": f"节点-{idx + 1}",
                "operator": "ops-user",
                "note": "ok",
                "event_time": (base + timedelta(hours=idx + 1)).isoformat(),
            },
        )
        assert res.status_code == 201

    after_signed = client.post(
        f"/orders/{order_id}/events",
        json={
            "stage": "signed",
            "location": "签收后再提交",
            "operator": "ops-user",
            "note": "invalid",
            "event_time": (base + timedelta(hours=10)).isoformat(),
        },
    )
    assert after_signed.status_code == 400
    assert "already completed" in after_signed.json()["detail"]


def test_sample_orders_endpoint_and_depth(tmp_path):
    db_file = tmp_path / "test_samples.db"
    db_url = f"sqlite:///{db_file}"
    client = TestClient(create_test_app(db_url))

    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    session = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
    try:
        seed_demo_orders(session)
    finally:
        session.close()

    res = client.get("/sample-orders")
    assert res.status_code == 200
    assert res.json()["order_nos"] == [
        "YD20260803001",
        "YD20260803002",
        "YD20260803003",
        "YD20260803004",
        "YD20260803005",
    ]

    expected_counts = {
        "YD20260803001": 5,
        "YD20260803002": 5,
        "YD20260803003": 3,
        "YD20260803004": 2,
        "YD20260803005": 1,
    }

    session = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
    try:
        from app.models import Order

        for order_no, expected in expected_counts.items():
            order = session.query(Order).filter(Order.order_no == order_no).first()
            assert order is not None
            count = (
                session.query(TrackingEvent)
                .filter(TrackingEvent.order_id == order.id)
                .count()
            )
            assert count == expected
    finally:
        session.close()
