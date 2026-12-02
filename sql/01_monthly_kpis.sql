-- Monthly revenue, orders, customers and average order value (AOV),
-- with how much revenue comes from returning customers.
WITH completed AS (
    SELECT * FROM orders WHERE status = 'completed'
),
ranked AS (
    SELECT
        *,
        row_number() OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS order_number
    FROM completed
)
SELECT
    date_trunc('month', order_date)::DATE                              AS month,
    round(sum(net_revenue), 2)                                         AS revenue,
    count(*)                                                           AS orders,
    count(DISTINCT customer_id)                                        AS customers,
    round(sum(net_revenue) / count(*), 2)                              AS avg_order_value,
    count(*) FILTER (WHERE order_number = 1)                           AS new_customers,
    round(coalesce(sum(net_revenue) FILTER (WHERE order_number > 1), 0), 2) AS returning_revenue,
    round(100.0 * coalesce(sum(net_revenue) FILTER (WHERE order_number > 1), 0) / sum(net_revenue), 1)
                                                                       AS returning_revenue_pct
FROM ranked
GROUP BY 1
ORDER BY 1;
