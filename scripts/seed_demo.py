"""Create realistic synthetic demo appointments and orders for local demonstrations."""
from datetime import date, timedelta, datetime, timezone

from src.db import get_connection


DEMO_APPOINTMENTS = [
    {
        "therapist_id": 1,
        "treatment_id": 1,
        "customer_name": "林雅婷",
        "customer_phone": "0912-345-678",
        "day_offset": 1,
        "time_slot": "09:00",
        "complaint": "肩頸痠痛與久坐上班不適",
        "status": "booked",
    },
    {
        "therapist_id": 1,
        "treatment_id": 1,
        "customer_name": "陳冠宇",
        "customer_phone": "0923-456-789",
        "day_offset": 1,
        "time_slot": "10:30",
        "complaint": "下背緊繃、跑步後腰部不適",
        "status": "booked",
    },
    {
        "therapist_id": 1,
        "treatment_id": 1,
        "customer_name": "張佳蓉",
        "customer_phone": "0934-567-890",
        "day_offset": -1,
        "time_slot": "14:00",
        "complaint": "右肩抬舉受限，已完成階段療程",
        "status": "completed",
    },
]

DEMO_ORDERS = [
    {
        "customer_name": "黃志豪",
        "customer_phone": "0945-678-901",
        "quantity": 1,
        "status": "pending",
    },
    {
        "customer_name": "吳佩珊",
        "customer_phone": "0956-789-012",
        "quantity": 1,
        "status": "picked_up",
    },
]


def main():
    conn = get_connection()
    try:
        now_iso = datetime.now(timezone.utc).isoformat()
        base_date = date.today()

        for appt in DEMO_APPOINTMENTS:
            exists = conn.execute(
                "SELECT 1 FROM appointments WHERE customer_name = ? AND customer_phone = ?",
                (appt["customer_name"], appt["customer_phone"]),
            ).fetchone()
            if exists:
                continue

            appt_date = (base_date + timedelta(days=appt["day_offset"])).isoformat()
            conn.execute(
                """INSERT INTO appointments
                   (therapist_id, treatment_id, customer_name, customer_phone,
                    appt_date, time_slot, complaint, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    appt["therapist_id"],
                    appt["treatment_id"],
                    appt["customer_name"],
                    appt["customer_phone"],
                    appt_date,
                    appt["time_slot"],
                    appt["complaint"],
                    appt["status"],
                    now_iso,
                ),
            )

        products = conn.execute(
            "SELECT id, price, stock FROM products ORDER BY id"
        ).fetchall()

        for idx, order in enumerate(DEMO_ORDERS):
            exists = conn.execute(
                "SELECT 1 FROM orders WHERE customer_name = ? AND customer_phone = ?",
                (order["customer_name"], order["customer_phone"]),
            ).fetchone()
            if exists or not products:
                continue

            product = products[idx % len(products)]
            qty = order["quantity"]
            if product["stock"] >= qty:
                conn.execute(
                    "UPDATE products SET stock = stock - ? WHERE id = ?",
                    (qty, product["id"]),
                )
                total_price = product["price"] * qty
                conn.execute(
                    """INSERT INTO orders
                       (product_id, customer_name, customer_phone, quantity,
                        total_price, status, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        product["id"],
                        order["customer_name"],
                        order["customer_phone"],
                        qty,
                        total_price,
                        order["status"],
                        now_iso,
                    ),
                )

        conn.commit()
        next_day = (base_date + timedelta(days=1)).isoformat()
        print(f"Demo data ready. Upcoming schedule date: {next_day}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
