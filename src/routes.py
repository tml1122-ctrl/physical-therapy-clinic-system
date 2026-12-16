from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from src.db import get_connection
from src.errors import AppError
from src.facade import ClinicFacade
from src.repository import ClinicRepository


UI_DIR = Path(__file__).resolve().parent.parent / "ui"


class AppointmentCreateRequest(BaseModel):
    therapist_id: int | None = None
    treatment_id: int | None = None
    customer_name: str | None = None
    customer_phone: str | None = None
    appt_date: str | None = None
    time_slot: str | None = None
    complaint: str | None = None


class ScheduleCreateRequest(BaseModel):
    therapist_id: int | None = None
    work_date: str | None = None
    time_slot: str | None = None


class OrderCreateRequest(BaseModel):
    product_id: int | None = None
    customer_name: str | None = None
    customer_phone: str | None = None
    quantity: int | None = None


class ProductRestockRequest(BaseModel):
    quantity: int | None = None


class AppointmentRescheduleRequest(BaseModel):
    appt_date: str | None = None
    time_slot: str | None = None


def _error_response(exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.error_code, "message": exc.message},
    )


def create_app() -> FastAPI:
    app = FastAPI(title="禾新物理治療所｜預約、班表與副產品系統")
    conn = get_connection()
    repo = ClinicRepository(conn)
    facade = ClinicFacade(repo)

    @app.get("/")
    def index():
        return FileResponse(UI_DIR / "index.html")

    @app.get("/api/overview")
    def get_overview():
        return {
            "summary": facade.get_dashboard_summary(),
            "catalog": facade.list_catalog(),
        }

    @app.get("/api/schedules")
    def get_schedules(work_date: str | None = None, therapist_id: int | None = None):
        return {"items": facade.list_schedules(work_date, therapist_id)}

    @app.post("/api/schedules")
    def post_schedule(payload: ScheduleCreateRequest):
        try:
            item = facade.create_schedule(payload.therapist_id, payload.work_date, payload.time_slot)
            return {"item": item}
        except AppError as exc:
            return _error_response(exc)

    @app.get("/api/appointments")
    def get_appointments(status: str | None = "all", query: str | None = None):
        return {"items": facade.list_appointments(status, query)}

    @app.post("/api/appointments")
    def post_appointment(payload: AppointmentCreateRequest):
        try:
            item = facade.create_appointment(
                therapist_id=payload.therapist_id,
                treatment_id=payload.treatment_id,
                customer_name=payload.customer_name,
                customer_phone=payload.customer_phone,
                appt_date=payload.appt_date,
                time_slot=payload.time_slot,
                complaint=payload.complaint,
            )
            return {"item": item}
        except AppError as exc:
            return _error_response(exc)

    @app.post("/api/appointments/{appt_id}/complete")
    def post_complete_appointment(appt_id: int):
        try:
            item = facade.complete_appointment(appt_id)
            return {"item": item}
        except AppError as exc:
            return _error_response(exc)

    @app.post("/api/appointments/{appt_id}/cancel")
    def post_cancel_appointment(appt_id: int):
        try:
            item = facade.cancel_appointment(appt_id)
            return {"item": item}
        except AppError as exc:
            return _error_response(exc)

    @app.post("/api/appointments/{appt_id}/reschedule")
    def post_reschedule_appointment(appt_id: int, payload: AppointmentRescheduleRequest):
        try:
            item = facade.reschedule_appointment(
                appt_id=appt_id,
                appt_date=payload.appt_date,
                time_slot=payload.time_slot,
            )
            return {"item": item}
        except AppError as exc:
            return _error_response(exc)

    @app.post("/api/products/{product_id}/restock")
    def post_restock_product(product_id: int, payload: ProductRestockRequest):
        try:
            item = facade.restock_product(product_id=product_id, quantity=payload.quantity)
            return {"item": item}
        except AppError as exc:
            return _error_response(exc)

    @app.get("/api/orders")
    def get_orders():
        return {"items": facade.list_orders()}

    @app.post("/api/orders")
    def post_order(payload: OrderCreateRequest):
        try:
            item = facade.create_order(
                product_id=payload.product_id,
                customer_name=payload.customer_name,
                customer_phone=payload.customer_phone,
                quantity=payload.quantity,
            )
            return {"item": item}
        except AppError as exc:
            return _error_response(exc)

    @app.post("/api/orders/{order_id}/pickup")
    def post_pickup_order(order_id: int):
        try:
            item = facade.pickup_order(order_id)
            return {"item": item}
        except AppError as exc:
            return _error_response(exc)

    @app.post("/api/orders/{order_id}/cancel")
    def post_cancel_order(order_id: int):
        try:
            item = facade.cancel_order(order_id)
            return {"item": item}
        except AppError as exc:
            return _error_response(exc)

    app.mount("/ui", StaticFiles(directory=UI_DIR), name="ui")
    return app


app = create_app()