-- Customer quality by acquisition channel.
-- Only customers who signed up in the first year are included, so every
-- customer has had at least 12 months to buy again (a fair comparison).
WITH completed AS (
    SELECT * FROM orders WHERE status = 'completed'
),
eligible AS (
    SELECT *
    FROM customers
    WHERE signup_date < (SELECT min(signup_date) + INTERVAL 1 YEAR FROM customers)
),
per_customer AS (
    SELECT
        c.customer_id,
        c.acquisition_channel,
        count(o.order_id)                AS orders,
        coalesce(sum(o.net_revenue), 0)  AS revenue
    FROM eligible c
    LEFT JOIN completed o USING (customer_id)
    GROUP BY 1, 2
)
SELECT
    acquisition_channel                                         AS channel,
    count(*)                                                    AS customers,
    round(avg(orders), 2)                                       AS avg_orders,
    round(100.0 * avg(CASE WHEN orders >= 2 THEN 1 ELSE 0 END), 1) AS repeat_rate_pct,
    round(avg(revenue), 2)                                      AS revenue_per_customer,
    round(sum(revenue), 2)                                      AS total_revenue
FROM per_customer
GROUP BY 1
ORDER BY revenue_per_customer DESC;
