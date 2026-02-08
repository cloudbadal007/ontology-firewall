-- Sample Sales Database Schema
-- Used with ontology-firewall examples

CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(200),
    phone VARCHAR(20),
    tier VARCHAR(20) DEFAULT 'standard' CHECK(tier IN ('standard', 'premium', 'enterprise')),
    credit_limit DECIMAL(10, 2) DEFAULT 5000.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(200) NOT NULL,
    sku VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL CHECK(price >= 0),
    cost DECIMAL(10, 2) CHECK(cost >= 0),
    stock INTEGER DEFAULT 0 CHECK(stock >= 0),
    category VARCHAR(50),
    weight_kg DECIMAL(5, 2),
    active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending' CHECK(status IN ('pending', 'confirmed', 'shipped', 'delivered', 'cancelled')),
    subtotal DECIMAL(10, 2),
    discount_total DECIMAL(10, 2) DEFAULT 0.00,
    tax DECIMAL(10, 2) DEFAULT 0.00,
    shipping_cost DECIMAL(10, 2) DEFAULT 0.00,
    total DECIMAL(10, 2),
    notes TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS order_items (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    unit_price DECIMAL(10, 2) NOT NULL CHECK(unit_price >= 0),
    discount DECIMAL(3, 2) DEFAULT 0.00 CHECK(discount >= 0 AND discount <= 1),
    line_total DECIMAL(10, 2),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    amount DECIMAL(10, 2) NOT NULL CHECK(amount > 0),
    method VARCHAR(30) NOT NULL CHECK(method IN ('credit_card', 'debit_card', 'bank_transfer', 'paypal')),
    status VARCHAR(20) DEFAULT 'pending' CHECK(status IN ('pending', 'completed', 'failed', 'refunded')),
    transaction_id VARCHAR(100),
    processed_at TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

-- Indexes
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_order_items_product ON order_items(product_id);
CREATE INDEX idx_payments_order ON payments(order_id);

-- Sample Data
INSERT INTO customers (name, email, tier, credit_limit) VALUES
    ('Acme Corporation', 'purchasing@acme.com', 'enterprise', 100000.00),
    ('Globex Industries', 'orders@globex.com', 'premium', 50000.00),
    ('Initech LLC', 'procurement@initech.com', 'standard', 10000.00),
    ('Umbrella Corp', 'supply@umbrella.com', 'premium', 75000.00);

INSERT INTO products (name, sku, price, cost, stock, category) VALUES
    ('Enterprise Widget Pro', 'EWP-001', 499.99, 200.00, 150, 'enterprise'),
    ('Standard Widget', 'SW-001', 49.99, 20.00, 500, 'standard'),
    ('Premium Gadget', 'PG-001', 299.99, 120.00, 75, 'premium'),
    ('Basic Connector', 'BC-001', 9.99, 3.00, 2000, 'accessories'),
    ('Ultra Processor', 'UP-001', 1499.99, 800.00, 25, 'enterprise');

INSERT INTO orders (customer_id, status, subtotal, total) VALUES
    (1, 'confirmed', 2499.95, 2624.95),
    (2, 'pending', 599.98, 629.98),
    (3, 'shipped', 49.99, 57.99);
