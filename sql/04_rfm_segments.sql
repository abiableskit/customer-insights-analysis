-- RFM segmentation: score every customer on Recency, Frequency and Monetary
-- value (1 = worst, 5 = best) and map the scores to named segments.
WITH completed AS (
    SELECT * FROM orders WHERE status = 'completed'
),
snapshot AS (
    SELECT max(order_date) + INTERVAL 1 DAY AS as_of FROM completed
),
rfm AS (
    SELECT
        customer_id,
        datediff('day', max(order_date), (SELECT as_of FROM snapshot)) AS recency_days,
        count(*)                                                      AS frequency,
        round(sum(net_revenue), 2)                                    AS monetary
    FROM completed
    GROUP BY 1
),
scored AS (
    SELECT
        *,
        -- quintiles; customer_id breaks ties so results are repeatable
        ntile(5) OVER (ORDER BY recency_days DESC, customer_id) AS r_score,
        -- most customers buy once, so frequency uses fixed bands, not quintiles
        CASE
            WHEN frequency >= 6 THEN 5
            WHEN frequency >= 4 THEN 4
            WHEN frequency = 3  THEN 3
            WHEN frequency = 2  THEN 2
            ELSE 1
        END                                                     AS f_score,
        ntile(5) OVER (ORDER BY monetary, customer_id)          AS m_score
    FROM rfm
)
SELECT
    *,
    CASE
        WHEN r_score >= 4 AND f_score >= 3 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 2 THEN 'Loyal'
        WHEN r_score >= 4 AND f_score = 1  THEN 'New'
        WHEN r_score <= 2 AND f_score >= 2 THEN 'At risk'
        WHEN r_score = 3  AND f_score = 1  THEN 'Needs attention'
        ELSE 'Lost'
    END AS segment
FROM scored
ORDER BY customer_id;
