-- Monthly cohort retention: of the customers who first bought in a month,
-- what share bought again N months later?
WITH completed AS (
    SELECT * FROM orders WHERE status = 'completed'
),
first_purchase AS (
    SELECT customer_id, date_trunc('month', min(order_date)) AS cohort_month
    FROM completed
    GROUP BY 1
),
activity AS (
    SELECT DISTINCT
        o.customer_id,
        f.cohort_month,
        datediff('month', f.cohort_month, date_trunc('month', o.order_date)) AS months_since_first
    FROM completed o
    JOIN first_purchase f USING (customer_id)
),
cohort_size AS (
    SELECT cohort_month, count(*) AS cohort_size
    FROM first_purchase
    GROUP BY 1
)
SELECT
    a.cohort_month::DATE                               AS cohort_month,
    s.cohort_size,
    a.months_since_first,
    count(*)                                           AS active_customers,
    round(100.0 * count(*) / s.cohort_size, 1)         AS retention_pct
FROM activity a
JOIN cohort_size s USING (cohort_month)
GROUP BY a.cohort_month, s.cohort_size, a.months_since_first
ORDER BY 1, 3;
