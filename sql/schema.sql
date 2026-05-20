-- =============================================================================
-- schema.sql  –  Retail Sales Performance Analysis System
-- Compatible with PostgreSQL 13+
-- =============================================================================

CREATE TABLE IF NOT EXISTS regions (
    region_id   SERIAL PRIMARY KEY,
    region_name VARCHAR(50) NOT NULL UNIQUE,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    category_id   SERIAL PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    product_id   VARCHAR(20) PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    category_id  INT REFERENCES categories(category_id),
    sub_category VARCHAR(100),
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id       VARCHAR(20) PRIMARY KEY,
    customer_segment  VARCHAR(50),
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id    VARCHAR(20) PRIMARY KEY,
    date              DATE NOT NULL,
    customer_id       VARCHAR(20) REFERENCES customers(customer_id),
    region_id         INT  REFERENCES regions(region_id),
    city              VARCHAR(100),
    product_id        VARCHAR(20) REFERENCES products(product_id),
    unit_price        NUMERIC(10,2) NOT NULL,
    cost_per_unit     NUMERIC(10,2) NOT NULL,
    quantity          INT NOT NULL,
    discount          NUMERIC(5,2) DEFAULT 0,
    revenue           NUMERIC(12,2) NOT NULL,
    profit            NUMERIC(12,2) NOT NULL,
    payment_method    VARCHAR(50),
    channel           VARCHAR(50),
    return_flag       SMALLINT DEFAULT 0,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for query performance
CREATE INDEX IF NOT EXISTS idx_transactions_date       ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_transactions_region     ON transactions(region_id);
CREATE INDEX IF NOT EXISTS idx_transactions_customer   ON transactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_transactions_product    ON transactions(product_id);
CREATE INDEX IF NOT EXISTS idx_transactions_channel    ON transactions(channel);
