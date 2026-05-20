-- =============================================================================
-- queries.sql  –  Core analytical queries with JOINs, aggregations,
--                 and window functions
-- =============================================================================

-- ── 1. Monthly Revenue & Profit Trend ────────────────────────────────────────
SELECT
    DATE_TRUNC('month', t.date)        AS month,
    r.region_name,
    SUM(t.revenue)                     AS total_revenue,
    SUM(t.profit)                      AS total_profit,
    ROUND(SUM(t.profit) / NULLIF(SUM(t.revenue), 0) * 100, 2) AS profit_margin_pct,
    COUNT(*)                           AS transaction_count,
    -- Running total revenue per region (window function)
    SUM(SUM(t.revenue)) OVER (
        PARTITION BY r.region_name
        ORDER BY DATE_TRUNC('month', t.date)
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    )                                  AS running_revenue
FROM transactions t
JOIN regions r ON t.region_id = r.region_id
WHERE t.return_flag = 0
GROUP BY 1, 2
ORDER BY 1, 2;


-- ── 2. Category Performance with Rank ────────────────────────────────────────
SELECT
    c.category_name,
    SUM(t.revenue)                          AS total_revenue,
    SUM(t.profit)                           AS total_profit,
    ROUND(AVG(t.discount) * 100, 2)         AS avg_discount_pct,
    COUNT(DISTINCT t.customer_id)           AS unique_customers,
    RANK() OVER (ORDER BY SUM(t.revenue) DESC) AS revenue_rank
FROM transactions t
JOIN products p ON t.product_id = p.product_id
JOIN categories c ON p.category_id = c.category_id
GROUP BY c.category_name
ORDER BY total_revenue DESC;


-- ── 3. Seasonal Patterns (Quarter × Category heatmap data) ───────────────────
SELECT
    EXTRACT(YEAR  FROM t.date)::INT AS year,
    EXTRACT(QUARTER FROM t.date)::INT AS quarter,
    c.category_name,
    SUM(t.revenue)                  AS revenue,
    SUM(t.quantity)                 AS units_sold,
    ROUND(SUM(t.profit) / NULLIF(SUM(t.revenue), 0) * 100, 2) AS margin_pct
FROM transactions t
JOIN products p ON t.product_id = p.product_id
JOIN categories c ON p.category_id = c.category_id
GROUP BY 1, 2, 3
ORDER BY 1, 2, revenue DESC;


-- ── 4. Customer Segment LTV & AOV ─────────────────────────────────────────────
SELECT
    cu.customer_segment,
    COUNT(DISTINCT t.customer_id)            AS customer_count,
    SUM(t.revenue)                           AS total_revenue,
    ROUND(AVG(t.revenue), 2)                 AS avg_order_value,
    ROUND(SUM(t.revenue) / NULLIF(COUNT(DISTINCT t.customer_id), 0), 2) AS revenue_per_customer,
    -- 30-day rolling avg revenue per segment (window function)
    ROUND(AVG(t.revenue) OVER (
        PARTITION BY cu.customer_segment
        ORDER BY t.date
        ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ), 2) AS rolling_30d_avg_revenue
FROM transactions t
JOIN customers cu ON t.customer_id = cu.customer_id
GROUP BY cu.customer_segment, t.date, t.revenue
ORDER BY total_revenue DESC;


-- ── 5. Top Products by Region (dense rank) ────────────────────────────────────
WITH product_region AS (
    SELECT
        r.region_name,
        p.product_name,
        c.category_name,
        SUM(t.revenue)  AS revenue,
        SUM(t.quantity) AS units_sold
    FROM transactions t
    JOIN regions   r ON t.region_id  = r.region_id
    JOIN products  p ON t.product_id = p.product_id
    JOIN categories c ON p.category_id = c.category_id
    GROUP BY r.region_name, p.product_name, c.category_name
),
ranked AS (
    SELECT *,
        DENSE_RANK() OVER (PARTITION BY region_name ORDER BY revenue DESC) AS rnk
    FROM product_region
)
SELECT region_name, product_name, category_name, revenue, units_sold, rnk
FROM ranked
WHERE rnk <= 10
ORDER BY region_name, rnk;


-- ── 6. Channel Effectiveness ──────────────────────────────────────────────────
SELECT
    channel,
    COUNT(*)                          AS transactions,
    SUM(revenue)                      AS total_revenue,
    ROUND(AVG(revenue), 2)            AS avg_revenue,
    ROUND(AVG(discount) * 100, 2)     AS avg_discount_pct,
    SUM(return_flag)                  AS returns,
    ROUND(SUM(return_flag)::NUMERIC / COUNT(*) * 100, 2) AS return_rate_pct
FROM transactions
GROUP BY channel
ORDER BY total_revenue DESC;
