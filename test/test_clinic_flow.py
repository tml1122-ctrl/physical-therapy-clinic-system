from pathlib import Path
import sqlite3
import pytest
from fastapi.testclient import TestClient

from src.db import get_connection
from src.errors import AppError
from src.facade import ClinicFacade
from src.migrate import run_migrations
from src.repository import ClinicRepository
from src.routes import create_app


MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"


@pytest.fixture()
def facade(tmp_path: Path) -> ClinicFacade:
    db_file = tmp_path / "test_clinic.db"
    conn = sqlite3.connect(db_file, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    run_migrations(conn, MIGRATIONS_DIR)
    repo = ClinicRepository(conn)
    try:
        yield ClinicFacade(repo)
    finally:
        conn.close()


def test_appointment_conflict_and_cancel_releases_slot(facade: ClinicFacade):
    created = facade.create_appointment(
        therapist_id=1,
        treatment_id=1,
        customer_name="測試病患A",
        customer_phone="0910-000-111",
        appt_date="2026-12-10",
        time_slot="10:00",
        complaint="肩頸痠痛",
    )
    assert created["status"] == "booked"

    with pytest.raises(AppError):
        facade.create_appointment(
            therapist_id=1,
            treatment_id=1,
            customer_name="測試病患B",
            customer_phone="0910-000-222",
            appt_date="2026-12-10",
            time_slot="10:00",
            complaint="同時間衝突",
        )

    cancelled = facade.cancel_appointment(created["id"])
    assert cancelled["status"] == "cancelled"

    rebooked = facade.create_appointment(
        therapist_id=1,
        treatment_id=1,
        customer_name="測試病患B",
        customer_phone="0910-000-222",
        appt_date="2026-12-10",
        time_slot="10:00",
        complaint="時段已釋出",
    )
    assert rebooked["status"] == "booked"


def test_order_stock_deduction_and_cancel_restores_stock(facade: ClinicFacade):
    overview_before = facade.get_dashboard_summary()
    products = facade.list_catalog()["products"]
    target = products[0]
    initial_stock = target["stock"]

    order = facade.create_order(
        product_id=target["id"],
        customer_name="王小明",
        customer_phone="0922-333-444",
        quantity=1,
    )
    assert order["status"] == "pending"

    after_order_stock = next(
        p["stock"] for p in facade.list_catalog()["products"] if p["id"] == target["id"]
    )
    assert after_order_stock == initial_stock - 1

    cancelled = facade.cancel_order(order["id"])
    assert cancelled["status"] == "cancelled"

    restored_stock = next(
        p["stock"] for p in facade.list_catalog()["products"] if p["id"] == target["id"]
    )
    assert restored_stock == initial_stock
    assert overview_before is not None


def test_ui_route_serves_html(monkeypatch, tmp_path: Path):
    db_file = tmp_path / "web_clinic.db"

    def _fake_get_connection():
        conn = sqlite3.connect(db_file, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        run_migrations(conn, MIGRATIONS_DIR)
        return conn

    monkeypatch.setattr("src.routes.get_connection", _fake_get_connection)
    app = create_app()
    client = TestClient(app)

    resp = client.get("/")
    assert resp.status_code == 200
    assert "禾新物理治療所" in resp.text