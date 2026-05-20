-- =============================================================================
-- transformations.sql
-- Core analytical queries used by the pipeline.
-- Designed for PostgreSQL; SQLite-compatible variants noted where different.
-- =============================================================================


-- ── 1. Daily Aggregation ──────────────────────────────────────────────────────
INSERT INTO agg_daily (date, region, category, daily_revenue, daily_profit, daily_orders, daily_units)
SELECT
    ft.date,
    ft.region,
    ft.category,
    SUM(ft.revenue)         AS daily_revenue,
    SUM(ft.profit)          AS daily_profit,
    COUNT(ft.transaction_id)AS daily_orders,
    SUM(ft.quantity)        AS daily_units
FROM  fact_transactions ft
WHERE ft.return_flag = 0
GROUP BY ft.date, ft.region, ft.category
ON CONFLICT (date, region, category) DO UPDATE
    SET daily_revenue = EXCLUDED.daily_revenue,
        daily_profit  = EXCLUDED.daily_profit,
        daily_orders  = EXCLUDED.daily_orders,
        daily_units   = EXCLUDED.daily_units;


-- ── 2. Monthly Aggregation with JOIN to dim_date ──────────────────────────────
INSERT INTO agg_monthly
SELECT
    dd.year,
    dd.month,
    dd.quarter,
    dd.year_month,
    ft.region,
    ft.category,
    SUM(ft.revenue)                         AS revenue,
    SUM(ft.profit)                          AS profit,
    COUNT(ft.transaction_id)               AS orders,
    SUM(ft.quantity)                        AS units_sold,
    ROUND(AVG(ft.revenue), 2)              AS avg_order_value,
    COUNT(DISTINCT ft.customer_id)         AS unique_customers,
    ROUND(SUM(ft.profit) / NULLIF(SUM(ft.revenue), 0) * 100, 2) AS profit_margin_pct
FROM  fact_transactions ft
JOIN  dim_date dd ON ft.date = dd.date
WHERE ft.return_flag = 0
GROUP BY dd.year, dd.month, dd.quarter, dd.year_month, ft.region, ft.category
ON CONFLICT (year, month, region, category) DO UPDATE
    SET revenue           = EXCLUDED.revenue,
        profit            = EXCLUDED.profit,
        orders            = EXCLUDED.orders,
        units_sold        = EXCLUDED.units_sold,
        avg_order_value   = EXCLUDED.avg_order_value,
        unique_customers  = EXCLUDED.unique_customers,
        profit_margin_pct = EXCLUDED.profit_margin_pct;


-- ── 3. Category × Region Summary ─────────────────────────────────────────────
INSERT INTO agg_cat_region
SELECT
    ft.category,
    ft.region,
    ROUND(SUM(ft.revenue), 2) AS revenue,
    ROUND(SUM(ft.profit),  2) AS profit,
    ROUND(SUM(ft.profit) / NULLIF(SUM(ft.revenue), 0) * 100, 2) AS profit_margin_pct
FROM  fact_transactions ft
WHERE ft.return_flag = 0
GROUP BY ft.category, ft.region
ON CONFLICT (category, region) DO UPDATE
    SET revenue           = EXCLUDED.revenue,
        profit            = EXCLUDED.profit,
        profit_margin_pct = EXCLUDED.profit_margin_pct;


-- ── 4. Product Summary with Window Function ───────────────────────────────────
INSERT INTO agg_product
WITH product_base AS (
    SELECT
        product_id,
        product_name,
        category,
        SUM(revenue)                 AS revenue,
        SUM(profit)                  AS profit,
        SUM(quantity)                AS units_sold,
        COUNT(transaction_id)        AS order_count,
        ROUND(SUM(profit) / NULLIF(SUM(revenue), 0) * 100, 2) AS profit_margin_pct
    FROM fact_transactions
    WHERE return_flag = 0
    GROUP BY product_id, product_name, category
)
SELECT
    *,
    DENSE_RANK() OVER (ORDER BY revenue DESC) AS revenue_rank
FROM product_base
ON CONFLICT (product_id) DO UPDATE
    SET revenue           = EXCLUDED.revenue,
        profit            = EXCLUDED.profit,
        units_sold        = EXCLUDED.units_sold,
        order_count       = EXCLUDED.order_count,
        profit_margin_pct = EXCLUDED.profit_margin_pct,
        revenue_rank      = EXCLUDED.revenue_rank;


-- =============================================================================
-- queries.sql — Analytical Queries (ready for Tableau / reporting)
-- =============================================================================

-- Q1: Rolling 30-day revenue per region (window function)
SELECT
    date,
    region,
    daily_revenue,
    ROUND(
        AVG(daily_revenue) OVER (
            PARTITION BY region
            ORDER BY date
            ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ), 2
    ) AS revenue_ma30
FROM agg_daily
ORDER BY region, date;


-- Q2: Top 5 categories by profit margin per region
WITH ranked AS (
    SELECT
        region,
        category,
        profit_margin_pct,
        RANK() OVER (PARTITION BY region ORDER BY profit_margin_pct DESC) AS rk
    FROM agg_cat_region
)
SELECT * FROM ranked WHERE rk <= 5 ORDER BY region, rk;


-- Q3: YoY revenue growth by region and quarter
WITH qtr AS (
    SELECT
        year, quarter, region,
        SUM(revenue) AS revenue
    FROM agg_monthly
    GROUP BY year, quarter, region
)
SELECT
    q.year,
    q.quarter,
    q.region,
    q.revenue,
    py.revenue                                              AS prev_year_revenue,
    ROUND((q.revenue - py.revenue) / py.revenue * 100, 2)  AS yoy_growth_pct
FROM qtr q
LEFT JOIN qtr py
    ON py.year = q.year - 1
    AND py.quarter = q.quarter
    AND py.region  = q.region
ORDER BY q.region, q.year, q.quarter;


-- Q4: Customer retention proxy — repeat buyers per month
SELECT
    year_month,
    COUNT(DISTINCT customer_id)   AS total_customers,
    SUM(unique_customers)         AS customer_months,
    ROUND(AVG(unique_customers), 0) AS avg_customers_per_segment
FROM agg_monthly
GROUP BY year_month
ORDER BY year_month;


-- Q5: Cumulative revenue by category (running total)
SELECT
    year_month,
    category,
    SUM(revenue)                                                         AS monthly_revenue,
    SUM(SUM(revenue)) OVER (PARTITION BY category ORDER BY year_month)  AS cumulative_revenue
FROM agg_monthly
GROUP BY year_month, category
ORDER BY category, year_month;
