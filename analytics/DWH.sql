CREATE SCHEMA dwh;

CREATE TABLE
    dwh.dim_customer (
        customer_id INT PRIMARY KEY,
        full_name VARCHAR(200),
        country VARCHAR(100),
        city VARCHAR(100)
    );

CREATE TABLE
    dwh.dim_product (
        product_id INT PRIMARY KEY,
        product_name VARCHAR(200),
        category VARCHAR(100),
        subcategory VARCHAR(100),
        current_price NUMERIC(10, 2)
    );

CREATE TABLE
    dwh.fact_sales (
        sales_id SERIAL PRIMARY KEY,
        order_date TIMESTAMP,
        customer_id INT,
        product_id INT,
        quantity INT,
        total_amount NUMERIC(10, 2)
    );

CREATE TABLE
    dwh.dim_date (
        date_key DATE PRIMARY KEY,
        year INT,
        quarter INT,
        month INT,
        month_name VARCHAR(20),
        day_of_week INT,
        day_name VARCHAR(20),
        is_weekend BOOLEAN
    );

-- Populate dim_date table
INSERT INTO dwh.dim_date (date_key, year, quarter, month, month_name, day_of_week, day_name, is_weekend)
SELECT 
    datum::date as date_key,
    EXTRACT(YEAR FROM datum) as year,
    EXTRACT(QUARTER FROM datum) as quarter,
    EXTRACT(MONTH FROM datum) as month,
    TO_CHAR(datum, 'Month') as month_name,
    EXTRACT(ISODOW FROM datum) as day_of_week,
    TO_CHAR(datum, 'Day') as day_name,
    CASE 
        WHEN EXTRACT(ISODOW FROM datum) IN (6, 7) THEN TRUE 
        ELSE FALSE 
    END as is_weekend
FROM generate_series(
    '2021-01-01'::date, 
    '2025-12-31'::date, 
    '1 day'::interval
) as datum
ON CONFLICT (date_key) DO NOTHING;