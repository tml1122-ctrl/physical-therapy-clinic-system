CREATE TABLE IF NOT EXISTS therapists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    specialty TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS treatments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    duration_mins INTEGER NOT NULL,
    price INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    therapist_id INTEGER NOT NULL,
    work_date TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    UNIQUE (therapist_id, work_date, time_slot),
    FOREIGN KEY (therapist_id) REFERENCES therapists (id)
);

CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    therapist_id INTEGER NOT NULL,
    treatment_id INTEGER NOT NULL,
    customer_name TEXT NOT NULL,
    customer_phone TEXT NOT NULL,
    appt_date TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    complaint TEXT,
    status TEXT NOT NULL DEFAULT 'booked',
    created_at TEXT NOT NULL,
    FOREIGN KEY (therapist_id) REFERENCES therapists (id),
    FOREIGN KEY (treatment_id) REFERENCES treatments (id)
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    price INTEGER NOT NULL,
    stock INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    customer_name TEXT NOT NULL,
    customer_phone TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    total_price INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products (id)
);

INSERT INTO therapists (name, title, specialty) VALUES
    ('治療師甲', '資深物理治療師', '肩頸照護、姿勢評估'),
    ('治療師乙', '運動物理治療師', '運動傷害、肌力訓練'),
    ('治療師丙', '復健治療師', '下背照護、術後功能訓練');

INSERT INTO treatments (name, duration_mins, price) VALUES
    ('初次物理治療評估＋徒手治療', 50, 1500),
    ('深度徒手關節鬆動術', 40, 1200),
    ('運動治療與核心訓練指導', 45, 1100),
    ('儀器電療／熱敷舒緩療程', 30, 600);

INSERT INTO schedules (therapist_id, work_date, time_slot) VALUES
    (1, date('now', '+1 day'), '09:00'),
    (1, date('now', '+1 day'), '10:30'),
    (1, date('now', '+1 day'), '14:00'),
    (2, date('now', '+1 day'), '10:00'),
    (2, date('now', '+1 day'), '14:00'),
    (2, date('now', '+1 day'), '16:00'),
    (3, date('now', '+1 day'), '09:30'),
    (3, date('now', '+1 day'), '15:00');

INSERT INTO products (name, category, price, stock) VALUES
    ('高彈性肌內效貼布（5cm×5m）', '貼布耗材', 280, 25),
    ('可調式運動護膝（透氣款）', '護具支撐', 690, 12),
    ('高密度 EPP 筋膜按摩滾筒', '居家復健', 850, 8),
    ('肩頸熱敷舒緩護套', '護具支撐', 520, 15);
