"""Create synthetic demo appointments and orders for local/Colab demonstrations."""
from datetime import date, timedelta, datetime, timezone

from src.db import get_connection

def main():
    conn = get_connection()
    try:
        demo_date = (date.today() + timedelta(days=1)).isoformat()
        # Avoid duplicate demo records if the script is run more than once.
        appointment_exists = conn.execute(
            "SELECT 1 FROM appointments WHERE customer_name = ?", ("展示客戶甲",)
        ).fetchone()
        if not appointment_exists:
            conn.execute(
                """INSERT INTO appointments
                   (therapist_id, treatment_id, customer_name, customer_phone,
                    appt_date, time_slot, complaint, status, created_at)
                   VALUES (1, 1, ?, ?, ?, ?, ?, 'booked', ?)""",
                ("展示客戶甲", "0900-000-001", demo_date, "09:00",
                 "示範用資料，非真實病歷", datetime.now(timezone.utc).isoformat()),
            )
        order_exists = conn.execute(
            "SELECT 1 FROM orders WHERE customer_name = ?", ("展示客戶乙",)
        ).fetchone()
        if not order_exists:
            product = conn.execute(
                "SELECT id, price, stock FROM products ORDER BY id LIMIT 1"
            ).fetchone()
            if product and product["stock"] > 0:
                conn.execute("UPDATE products SET stock = stock - 1 WHERE id = ?", (product["id"],))
                conn.execute(
                    """INSERT INTO orders
                       (product_id, customer_name, customer_phone, quantity,
                        total_price, status, created_at)
                       VALUES (?, ?, ?, 1, ?, 'pending', ?)""",
                    (product["id"], "展示客戶乙", "0900-000-002", product["price"],
                     datetime.now(timezone.utc).isoformat()),
                )
        conn.commit()
        print(f"Demo data ready. Schedule date: {demo_date}")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
