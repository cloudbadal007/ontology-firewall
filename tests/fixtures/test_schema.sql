-- Test database schema for fixtures
CREATE TABLE IF NOT EXISTS test_customers (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(200)
);

CREATE TABLE IF NOT EXISTS test_products (
    id INTEGER PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    price FLOAT NOT NULL,
    stock INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS test_orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    total FLOAT,
    FOREIGN KEY (customer_id) REFERENCES test_customers(id)
);
