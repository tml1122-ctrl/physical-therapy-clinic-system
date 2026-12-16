import sqlite3
from datetime import datetime, timezone
from src.errors import AppError
from src.repository import ClinicRepository


class ClinicFacade:
    def __init__(self, repo: ClinicRepository) -> None:
        self.repo = repo

    def get_dashboard_summary(self) -> dict:
        appointments = self.repo.list_appointments()
        orders = self.repo.list_orders()
        active_appts = [a for a in appointments if a["status"] in ("booked", "completed")]
        booked_count = sum(1 for a in appointments if a["status"] == "booked")
        completed_count = sum(1 for a in appointments if a["status"] == "completed")
        appt_revenue = sum(int(a["price"]) for a in active_appts)

        active_orders = [o for o in orders if o["status"] != "cancelled"]
        order_revenue = sum(int(o["total_price"]) for o in active_orders)

        return {
            "booked_count": booked_count,
            "completed_count": completed_count,
            "pending_order_count": sum(1 for o in orders if o["status"] == "pending"),
            "estimated_revenue": appt_revenue + order_revenue,
        }

    def list_catalog(self) -> dict:
        return {
            "therapists": self.repo.list_therapists(),
            "treatments": self.repo.list_treatments(),
            "products": self.repo.list_products(),
        }

    def list_schedules(self, work_date: str | None = None, therapist_id: int | None = None) -> list[dict]:
        clean_date = (work_date or "").strip() or None
        schedules = self.repo.list_schedules(clean_date, therapist_id)
        booked_set = {
            (a["therapist_id"], a["appt_date"], a["time_slot"])
            for a in self.repo.list_appointments(status="booked")
        }
        result = []
        for s in schedules:
            is_booked = (s["therapist_id"], s["work_date"], s["time_slot"]) in booked_set
            result.append({**s, "is_booked": is_booked})
        return result

    def create_schedule(self, therapist_id: int | None, work_date: str | None, time_slot: str | None) -> dict:
        if not therapist_id:
            raise AppError(400, "INVALID_THERAPIST", "請選擇治療師")
        clean_date = (work_date or "").strip()
        clean_slot = (time_slot or "").strip()
        if not clean_date or not clean_slot:
            raise AppError(400, "INVALID_SCHEDULE", "請填寫排班日期與時段")
        if self.repo.get_therapist(therapist_id) is None:
            raise AppError(404, "THERAPIST_NOT_FOUND", "找不到指定的治療師")
        try:
            created = self.repo.create_schedule(therapist_id, clean_date, clean_slot)
        except sqlite3.IntegrityError:
            raise AppError(409, "DUPLICATE_SCHEDULE", "該治療師於此日期與時段已有排班")
        return {**created, "is_booked": False}

    def list_appointments(self, status: str | None = None, query: str | None = None) -> list[dict]:
        clean_status = (status or "all").strip()
        clean_query = (query or "").strip() or None
        return self.repo.list_appointments(clean_status, clean_query)

    def create_appointment(
        self,
        therapist_id: int | None,
        treatment_id: int | None,
        customer_name: str | None,
        customer_phone: str | None,
        appt_date: str | None,
        time_slot: str | None,
        complaint: str | None = None,
    ) -> dict:
        clean_name = (customer_name or "").strip()
        clean_phone = (customer_phone or "").strip()
        clean_date = (appt_date or "").strip()
        clean_slot = (time_slot or "").strip()
        clean_complaint = (complaint or "").strip() or None

        if not therapist_id or not treatment_id:
            raise AppError(400, "INVALID_SELECTION", "請選擇治療師與療程項目")
        if not clean_name or not clean_phone:
            raise AppError(400, "INVALID_CUSTOMER", "請填寫客戶姓名與聯絡電話")
        if not clean_date or not clean_slot:
            raise AppError(400, "INVALID_SLOT", "請選擇預約日期與時段")

        if self.repo.get_therapist(therapist_id) is None:
            raise AppError(404, "THERAPIST_NOT_FOUND", "找不到指定的治療師")
        if self.repo.get_treatment(treatment_id) is None:
            raise AppError(404, "TREATMENT_NOT_FOUND", "找不到指定的療程項目")

        if self.repo.has_booked_conflict(therapist_id, clean_date, clean_slot):
            raise AppError(409, "SLOT_CONFLICT", "此治療師在該日期與時段已有預約，請改選其他時段")

        now_iso = datetime.now(timezone.utc).isoformat()
        created = self.repo.create_appointment(
            therapist_id=therapist_id,
            treatment_id=treatment_id,
            customer_name=clean_name,
            customer_phone=clean_phone,
            appt_date=clean_date,
            time_slot=clean_slot,
            complaint=clean_complaint,
            created_at=now_iso,
        )
        return created

    def complete_appointment(self, appt_id: int) -> dict:
        appt = self.repo.get_appointment(appt_id)
        if appt is None:
            raise AppError(404, "NOT_FOUND", "找不到指定的預約紀錄")
        if appt["status"] != "booked":
            raise AppError(409, "INVALID_STATUS_TRANSITION", "僅「已預約」狀態的紀錄可標記完成")
        return self.repo.update_appointment_status(appt_id, "completed")

    def cancel_appointment(self, appt_id: int) -> dict:
        appt = self.repo.get_appointment(appt_id)
        if appt is None:
            raise AppError(404, "NOT_FOUND", "找不到指定的預約紀錄")
        if appt["status"] != "booked":
            raise AppError(409, "INVALID_STATUS_TRANSITION", "僅「已預約」狀態的紀錄可取消")
        return self.repo.update_appointment_status(appt_id, "cancelled")

    def reschedule_appointment(self, appt_id: int, appt_date: str | None, time_slot: str | None) -> dict:
        appt = self.repo.get_appointment(appt_id)
        if appt is None:
            raise AppError(404, "NOT_FOUND", "找不到指定的預約紀錄")
        if appt["status"] != "booked":
            raise AppError(409, "INVALID_STATUS_TRANSITION", "僅「已預約」狀態的紀錄可改期")

        new_date = (appt_date or "").strip()
        new_slot = (time_slot or "").strip()
        if not new_date or not new_slot:
            raise AppError(400, "INVALID_SLOT", "請選擇新的預約日期與時段")

        therapist_id = int(appt["therapist_id"])
        if new_date == appt["appt_date"] and new_slot == appt["time_slot"]:
            return appt

        # 若該治療師當天有建立排班表，檢查新時段是否在排班內
        if hasattr(self.repo, "list_schedules"):
            day_slots = self.repo.list_schedules(new_date, therapist_id)
            if day_slots and not any(s.get("time_slot") == new_slot for s in day_slots):
                raise AppError(409, "OUT_OF_SCHEDULE", "此治療師在該日期沒有這個排班時段")

        if self.repo.has_booked_conflict(therapist_id, new_date, new_slot):
            raise AppError(409, "SLOT_CONFLICT", "此治療師在該日期與時段已有預約，請改選其他時段")

        return self.repo.reschedule_appointment(appt_id, new_date, new_slot)

    def restock_product(self, product_id: int, quantity: int | None) -> dict:
        qty = int(quantity or 0)
        if qty <= 0:
            raise AppError(400, "INVALID_QUANTITY", "補貨數量必須大於 0")
        product = self.repo.get_product(product_id)
        if product is None:
            raise AppError(404, "PRODUCT_NOT_FOUND", "找不到指定的副產品")
        updated = self.repo.restock_product(product_id, qty)
        if updated is None:
            raise AppError(404, "PRODUCT_NOT_FOUND", "找不到指定的副產品")
        return updated

    def list_orders(self) -> list[dict]:
        return self.repo.list_orders()

    def create_order(
        self,
        product_id: int | None,
        customer_name: str | None,
        customer_phone: str | None,
        quantity: int | None,
    ) -> dict:
        clean_name = (customer_name or "").strip()
        clean_phone = (customer_phone or "").strip()
        qty = int(quantity or 0)

        if not product_id:
            raise AppError(400, "INVALID_PRODUCT", "請選擇副產品")
        if not clean_name or not clean_phone:
            raise AppError(400, "INVALID_CUSTOMER", "請填寫客戶姓名與聯絡電話")
        if qty <= 0:
            raise AppError(400, "INVALID_QUANTITY", "購買數量必須大於 0")

        product = self.repo.get_product(product_id)
        if product is None:
            raise AppError(404, "PRODUCT_NOT_FOUND", "找不到指定的副產品")
        if qty > int(product["stock"]):
            raise AppError(409, "INSUFFICIENT_STOCK", f"庫存不足（目前剩餘 {product['stock']} 件）")

        total_price = int(product["price"]) * qty
        now_iso = datetime.now(timezone.utc).isoformat()
        return self.repo.create_order_and_deduct_stock(
            product_id=product_id,
            customer_name=clean_name,
            customer_phone=clean_phone,
            quantity=qty,
            total_price=total_price,
            created_at=now_iso,
        )

    def pickup_order(self, order_id: int) -> dict:
        order = self.repo.get_order(order_id)
        if order is None:
            raise AppError(404, "NOT_FOUND", "找不到指定的訂單")
        if order["status"] != "pending":
            raise AppError(409, "INVALID_ORDER_STATUS", "僅「待取貨」訂單可標記已取貨")
        return self.repo.update_order_status_and_restore_stock(order_id, "picked_up")

    def cancel_order(self, order_id: int) -> dict:
        order = self.repo.get_order(order_id)
        if order is None:
            raise AppError(404, "NOT_FOUND", "找不到指定的訂單")
        if order["status"] != "pending":
            raise AppError(409, "INVALID_ORDER_STATUS", "僅「待取貨」訂單可取消")
        return self.repo.update_order_status_and_restore_stock(
            order_id=order_id,
            new_status="cancelled",
            restore_product_id=int(order["product_id"]),
            restore_qty=int(order["quantity"]),
        )