CREATE TABLE IF NOT EXISTS categories (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS orders (
    id BIGSERIAL PRIMARY KEY,
    order_date DATE NOT NULL,
    category_id VARCHAR(64) NOT NULL REFERENCES categories(id),
    status VARCHAR(32) NOT NULL CHECK (status IN ('completed', 'cancelled', 'pending')),
    total_amount NUMERIC(12, 2) NOT NULL CHECK (total_amount >= 0),
    customer_id VARCHAR(64) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_category ON orders(category_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);

INSERT INTO categories (id, name) VALUES
    ('electronics', 'Электроника'),
    ('books', 'Книги'),
    ('home', 'Дом и быт'),
    ('sports', 'Спорт'),
    ('beauty', 'Красота')
ON CONFLICT (id) DO NOTHING;

INSERT INTO orders (order_date, category_id, status, total_amount, customer_id) VALUES
    ('2026-01-02', 'electronics', 'completed', 45990.00, 'c-1001'),
    ('2026-01-03', 'books', 'completed', 2490.00, 'c-1002'),
    ('2026-01-04', 'home', 'cancelled', 7390.00, 'c-1003'),
    ('2026-01-05', 'sports', 'completed', 12800.00, 'c-1004'),
    ('2026-01-07', 'beauty', 'completed', 5400.00, 'c-1005'),
    ('2026-01-10', 'electronics', 'completed', 69990.00, 'c-1006'),
    ('2026-01-12', 'books', 'cancelled', 1990.00, 'c-1007'),
    ('2026-01-15', 'home', 'completed', 16850.00, 'c-1008'),
    ('2026-01-18', 'sports', 'pending', 9200.00, 'c-1009'),
    ('2026-01-22', 'beauty', 'completed', 8100.00, 'c-1010'),
    ('2026-01-27', 'electronics', 'completed', 32990.00, 'c-1011'),
    ('2026-01-29', 'home', 'completed', 22100.00, 'c-1012'),
    ('2026-02-01', 'books', 'completed', 3190.00, 'c-1013'),
    ('2026-02-03', 'electronics', 'completed', 88990.00, 'c-1014'),
    ('2026-02-05', 'sports', 'completed', 15600.00, 'c-1015'),
    ('2026-02-08', 'beauty', 'cancelled', 4700.00, 'c-1016'),
    ('2026-02-11', 'home', 'completed', 18450.00, 'c-1017'),
    ('2026-02-14', 'electronics', 'completed', 52990.00, 'c-1018'),
    ('2026-02-16', 'books', 'completed', 2780.00, 'c-1019'),
    ('2026-02-19', 'sports', 'cancelled', 11200.00, 'c-1020'),
    ('2026-02-21', 'beauty', 'completed', 6900.00, 'c-1021'),
    ('2026-02-24', 'home', 'completed', 24100.00, 'c-1022'),
    ('2026-02-27', 'electronics', 'pending', 104990.00, 'c-1023'),
    ('2026-03-02', 'books', 'completed', 4290.00, 'c-1024'),
    ('2026-03-04', 'electronics', 'completed', 73990.00, 'c-1025'),
    ('2026-03-06', 'home', 'completed', 19900.00, 'c-1026'),
    ('2026-03-09', 'sports', 'completed', 17600.00, 'c-1027'),
    ('2026-03-12', 'beauty', 'completed', 7600.00, 'c-1028'),
    ('2026-03-16', 'electronics', 'cancelled', 62990.00, 'c-1029'),
    ('2026-03-18', 'books', 'completed', 3590.00, 'c-1030'),
    ('2026-03-21', 'home', 'cancelled', 9400.00, 'c-1031'),
    ('2026-03-24', 'sports', 'completed', 20500.00, 'c-1032'),
    ('2026-03-27', 'beauty', 'pending', 8800.00, 'c-1033'),
    ('2026-03-29', 'electronics', 'completed', 94990.00, 'c-1034'),
    ('2026-03-31', 'home', 'completed', 28700.00, 'c-1035');
