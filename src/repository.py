import sqlite3


class ClinicRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    # --- 基礎目錄與班表 ---
    def list_therapists(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, name, title, specialty FROM therapists ORDER BY id ASC"
        ).fetchall()
        return [dict(r) for r in rows]

    def get_therapist(self, therapist_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT id, name, title, specialty FROM therapists WHERE id = ?",
            (therapist_id,),
        ).fetchone()
        return dict(row) if row else None

    def list_treatments(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, name, duration_mins, price FROM treatments ORDER BY id ASC"
        ).fetchall()
        return [dict(r) for r in rows]

    def get_treatment(self, treatment_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT id, name, duration_mins, price FROM treatments WHERE id = ?",
            (treatment_id,),
        ).fetchone()
        return dict(row) if row else None

    def list_schedules(self, work_date: str | None = None, therapist_id: int | None = None) -> list[dict]:
        sql = """
            SELECT s.id, s.therapist_id, t.name AS therapist_name, t.specialty,
                   s.work_date, s.time_slot
            FROM schedules s
            JOIN therapists t ON t.id = s.therapist_id
            WHERE 1=1
        """
        params: list = []
        if work_date:
            sql += " AND s.work_date = ?"
            params.append(work_date)
        if therapist_id:
            sql += " AND s.therapist_id = ?"
            params.append(therapist_id)
        sql += " ORDER BY s.work_date ASC, s.time_slot ASC, s.id ASC"
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def create_schedule(self, therapist_id: int, work_date: str, time_slot: str) -> dict | None:
        with self.conn:
            cur = self.conn.execute(
                """
                INSERT INTO schedules (therapist_id, work_date, time_slot)
                VALUES (?, ?, ?)
                """,
                (therapist_id, work_date, time_slot),
            )
            new_id = cur.lastrowid
        row = self.conn.execute(
            """
            SELECT s.id, s.therapist_id, t.name AS therapist_name, t.specialty,
                   s.work_date, s.time_slot
            FROM schedules s
            JOIN therapists t ON t.id = s.therapist_id
            WHERE s.id = ?
            """,
            (new_id,),
        ).fetchone()
        return dict(row) if row else None

    # --- 預約單 ---
    def list_appointments(self, status: str | None = None, query: str | None = None) -> list[dict]:
        sql = """
            SELECT a.id, a.therapist_id, th.name AS therapist_name,
                   a.treatment_id, tr.name AS treatment_name, tr.duration_mins, tr.price,
                   a.customer_name, a.customer_phone, a.appt_date, a.time_slot,
                   a.complaint, a.status, a.created_at
            FROM appointments a
            JOIN therapists th ON th.id = a.therapist_id
            JOIN treatments tr ON tr.id = a.treatment_id
            WHERE 1=1
        """
        params: list = []
        if status and status != "all":
            sql += " AND a.status = ?"
            params.append(status)
        if query:
            like = f"%{query}%"
            sql += " AND (a.customer_name LIKE ? OR a.customer_phone LIKE ?)"
            params.extend([like, like])
        sql += " ORDER BY a.appt_date ASC, a.time_slot ASC, a.id DESC"
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def get_appointment(self, appt_id: int) -> dict | None:
        row = self.conn.execute(
            """
            SELECT a.id, a.therapist_id, th.name AS therapist_name,
                   a.treatment_id, tr.name AS treatment_name, tr.duration_mins, tr.price,
                   a.customer_name, a.customer_phone, a.appt_date, a.time_slot,
                   a.complaint, a.status, a.created_at
            FROM appointments a
            JOIN therapists th ON th.id = a.therapist_id
            JOIN treatments tr ON tr.id = a.treatment_id
            WHERE a.id = ?
            """,
            (appt_id,),
        ).fetchone()
        return dict(row) if row else None

    def has_booked_conflict(self, therapist_id: int, appt_date: str, time_slot: str) -> bool:
        row = self.conn.execute(
            """
            SELECT 1 FROM appointments
            WHERE therapist_id = ? AND appt_date = ? AND time_slot = ? AND status = 'booked'
            LIMIT 1
            """,
            (therapist_id, appt_date, time_slot),
        ).fetchone()
        return row is not None

    def create_appointment(
        self,
        therapist_id: int,
        treatment_id: int,
        customer_name: str,
        customer_phone: str,
        appt_date: str,
        time_slot: str,
        complaint: str | None,
        created_at: str,
    ) -> dict | None:
        with self.conn:
            cur = self.conn.execute(
                """
                INSERT INTO appointments (
                    therapist_id, treatment_id, customer_name, customer_phone,
                    appt_date, time_slot, complaint, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'booked', ?)
                """,
                (
                    therapist_id, treatment_id, customer_name, customer_phone,
                    appt_date, time_slot, complaint, created_at,
                ),
            )
            new_id = cur.lastrowid
        return self.get_appointment(new_id)

    def update_appointment_status(self, appt_id: int, new_status: str) -> dict | None:
        with self.conn:
            self.conn.execute(
                "UPDATE appointments SET status = ? WHERE id = ?",
                (new_status, appt_id),
            )
        return self.get_appointment(appt_id)

    def is_slot_booked(
        self,
        therapist_id: int,
        appt_date: str,
        time_slot: str,
        exclude_appt_id: int | None = None,
    ) -> bool:
        sql = """
            SELECT 1 FROM appointments
            WHERE therapist_id = ?
              AND appt_date = ?
              AND time_slot = ?
              AND status = 'booked'
        """
        params: list = [therapist_id, appt_date, time_slot]
        if exclude_appt_id is not None:
            sql += " AND id != ?"
            params.append(exclude_appt_id)
        cur = self.conn.execute(sql, params)
        return cur.fetchone() is not None

    def reschedule_appointment(self, appt_id: int, appt_date: str, time_slot: str) -> dict | None:
        with self.conn:
            self.conn.execute(
                """
                UPDATE appointments
                SET appt_date = ?, time_slot = ?
                WHERE id = ?
                """,
                (appt_date, time_slot, appt_id),
            )
        return self.get_appointment(appt_id)

    # --- 副產品與訂單 ---
    def list_products(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, name, category, price, stock FROM products ORDER BY id ASC"
        ).fetchall()
        return [dict(r) for r in rows]

    def get_product(self, product_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT id, name, category, price, stock FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()
        return dict(row) if row else None

    def restock_product(self, product_id: int, add_qty: int) -> dict | None:
        with self.conn:
            self.conn.execute(
                "UPDATE products SET stock = stock + ? WHERE id = ?",
                (add_qty, product_id),
            )
            row = self.conn.execute(
                "SELECT id, name, category, price, stock FROM products WHERE id = ?",
                (product_id,),
            ).fetchone()
        return dict(row) if row else None

    def list_orders(self) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT o.id, o.product_id, p.name AS product_name, p.category,
                   o.customer_name, o.customer_phone, o.quantity, o.total_price,
                   o.status, o.created_at
            FROM orders o
            JOIN products p ON p.id = o.product_id
            ORDER BY o.id DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def get_order(self, order_id: int) -> dict | None:
        row = self.conn.execute(
            """
            SELECT o.id, o.product_id, p.name AS product_name, p.category,
                   o.customer_name, o.customer_phone, o.quantity, o.total_price,
                   o.status, o.created_at
            FROM orders o
            JOIN products p ON p.id = o.product_id
            WHERE o.id = ?
            """,
            (order_id,),
        ).fetchone()
        return dict(row) if row else None

    def create_order_and_deduct_stock(
        self,
        product_id: int,
        customer_name: str,
        customer_phone: str,
        quantity: int,
        total_price: int,
        created_at: str,
    ) -> dict | None:
        with self.conn:
            self.conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (quantity, product_id),
            )
            cur = self.conn.execute(
                """
                INSERT INTO orders (
                    product_id, customer_name, customer_phone,
                    quantity, total_price, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, 'pending', ?)
                """,
                (product_id, customer_name, customer_phone, quantity, total_price, created_at),
            )
            new_id = cur.lastrowid
        return self.get_order(new_id)

    def update_order_status_and_restore_stock(
        self, order_id: int, new_status: str, restore_product_id: int | None = None, restore_qty: int = 0
    ) -> dict | None:
        with self.conn:
            if restore_product_id is not None and restore_qty > 0:
                self.conn.execute(
                    "UPDATE products SET stock = stock + ? WHERE id = ?",
                    (restore_qty, restore_product_id),
                )
            self.conn.execute(
                "UPDATE orders SET status = ? WHERE id = ?",
                (new_status, order_id),
            )
        return self.get_order(order_id)