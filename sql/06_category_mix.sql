-- Revenue by category: this year vs last year, share of revenue, and refund rate.
WITH years AS (
    SELECT max(year(order_date)) AS this_year FROM orders
),
by_category AS (
    SELECT
        o.category,
        sum(o.net_revenue) FILTER (WHERE o.status = 'completed' AND year(o.order_date) = y.this_year - 1) AS last_year,
        sum(o.net_revenue) FILTER (WHERE o.status = 'completed' AND year(o.order_date) = y.this_year)     AS this_year,
        avg(CASE WHEN o.status = 'refunded' THEN 1 ELSE 0 END)                                            AS refund_rate
    FROM orders o
    CROSS JOIN years y
    GROUP BY 1
)
SELECT
    category,
    round(last_year, 2)                                    AS revenue_last_year,
    round(this_year, 2)                                    AS revenue_this_year,
    round(100.0 * (this_year / last_year - 1), 1)          AS growth_pct,
    round(100.0 * this_year / sum(this_year) OVER (), 1)   AS share_pct,
    round(100.0 * refund_rate, 1)                          AS refund_rate_pct
FROM by_category
ORDER BY revenue_this_year DESC;
