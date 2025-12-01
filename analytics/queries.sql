-- QUERY 1: Cumulative Income (Running Total)
-- Shows how much money the store made day-by-day, accumulating over time.
SELECT 
    DATE(order_date) as day,
    SUM(total_price) as daily_revenue,
    SUM(SUM(total_price)) OVER (ORDER BY DATE(order_date)) as cumulative_revenue
FROM orders
WHERE order_status = 'Settled'
GROUP BY DATE(order_date)
ORDER BY day DESC;

-- QUERY 2: Average Check by Month
-- Calculates the average order value for each month.
SELECT 
    TO_CHAR(order_date, 'YYYY-MM') as month,
    COUNT(order_id) as total_orders,
    ROUND(AVG(total_price), 2) as avg_check
FROM orders
WHERE order_status = 'Settled'
GROUP BY TO_CHAR(order_date, 'YYYY-MM')
ORDER BY month DESC;

-- QUERY 3: Top 10 Best-Selling Products (Ranked by Revenue)
-- Uses DENSE_RANK() to handle ties properly.
SELECT 
    p.product_name,
    p.category,
    SUM(oi.quantity) as total_units_sold,
    SUM(oi.line_total) as total_revenue,
    DENSE_RANK() OVER (ORDER BY SUM(oi.line_total) DESC) as rank
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o ON oi.order_id = o.order_id
WHERE o.order_status = 'Settled'
GROUP BY p.product_id, p.product_name, p.category
LIMIT 10;

-- QUERY 4: Category Hierarchy (Recursive CTE)
-- Builds a path string like "Electronics > Computers > Laptops"
WITH RECURSIVE CategoryTree AS (
    -- Anchor Member: Select unique top-level Categories (Level 1)
    SELECT 
        category as node_name, 
        NULL::text as parent_name, 
        1 as depth,
        category::text as path_string
    FROM products
    GROUP BY category

    UNION ALL

    -- Recursive Member: Join Subcategories to their parent Categories (Level 2)
    SELECT 
        p.subcategory as node_name,
        p.category as parent_name,
        ct.depth + 1 as depth,
        ct.path_string || ' > ' || p.subcategory as path_string
    FROM products p
    JOIN CategoryTree ct ON p.category = ct.node_name
    WHERE ct.depth = 1 -- Only join subcategories to top-level categories
    GROUP BY p.subcategory, p.category, ct.depth, ct.path_string
)
SELECT * FROM CategoryTree 
ORDER BY path_string;