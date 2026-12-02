-- A/B test: flat $4.95 shipping (control) vs free shipping over $50 (treatment).
-- Net revenue assumes each order costs us $4.95 to ship, whoever pays.
SELECT
    variant,
    count(*)                                             AS sessions,
    sum(converted)                                       AS orders,
    round(100.0 * avg(converted), 2)                     AS conversion_rate_pct,
    round(sum(revenue), 2)                               AS revenue,
    round(sum(revenue) / nullif(sum(converted), 0), 2)   AS avg_order_value,
    round(sum(revenue) / count(*), 3)                    AS revenue_per_session,
    round((sum(revenue) + sum(shipping_fee) - 4.95 * sum(converted)) / count(*), 3)
                                                         AS net_revenue_per_session
FROM ab_test_sessions
GROUP BY 1
ORDER BY 1;
