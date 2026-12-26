-- Zippto Night Owl — the 12 business questions in SQL
-- Engine: DuckDB (also runs in SQLite with minor date-function changes).
-- Tables (cleaned, see analysis.py / report M1):
--   cleaned_orders_since_launch  delivered orders since 2026-09-28, with
--     city (canonical), ist (IST timestamp), hour, hour_band, week (1-8),
--     night (bool), experiment_group, gmv, discount, delivery_fee,
--     net_revenue = 0.22*(gmv-discount)+delivery_fee, rider_cost,
--     contribution = net_revenue - rider_cost - 7 + refund_margin_adj,
--     on_time (1/0), customer_id, order_id
--   cleaned_all_statuses  all cleaned rows (DELIVERED/REFUNDED/CANCELLED)
--     with base_id (refund rows: order_id = original || '-R'), since_launch
--   experiment_assignment(customer_id, experiment_group)  -- 42,000 users
-- Night store cost: 2300 * 16 stores * 56 nights = 2060800; per night
-- order = 2060800 / 29343 = 70.23. Refunds attributed to original order.

-- Q1. Delivered orders after cleaning (all 16 weeks)  -> 316981
SELECT COUNT(*) AS delivered_orders
FROM cleaned_all_statuses
WHERE status = 'DELIVERED';

-- Q2. Net GMV by city since launch (delivered GMV + refund GMV, refunds
-- attributed to the original order's city)
-- -> Bengaluru 32123772 > Mumbai 29164027 > Gurugram 17017373 > Hyderabad 16815853
WITH delivered AS (
  SELECT city, SUM(gmv) AS delivered_gmv
  FROM cleaned_orders_since_launch GROUP BY city
),
refunds AS (
  SELECT o.city, SUM(r.gmv) AS refunds_gmv          -- r.gmv is negative
  FROM cleaned_all_statuses r
  JOIN cleaned_all_statuses o ON o.order_id = r.base_id
  WHERE r.status = 'REFUNDED' AND o.since_launch
  GROUP BY o.city
)
SELECT d.city, d.delivered_gmv, r.refunds_gmv,
       d.delivered_gmv + r.refunds_gmv AS net_gmv
FROM delivered d JOIN refunds r USING (city)
ORDER BY net_gmv DESC;

-- Q3. Night share of orders since launch  -> 16.89% (29343 / 173726)
SELECT SUM(CASE WHEN night THEN 1 ELSE 0 END) AS night_orders,
       COUNT(*) AS total_orders,
       100.0 * AVG(CASE WHEN night THEN 1.0 ELSE 0.0 END) AS night_share_pct
FROM cleaned_orders_since_launch;

-- Q4. AOV night / day  -> 475.08 / 575.30
SELECT night, COUNT(*) AS orders, AVG(gmv) AS aov
FROM cleaned_orders_since_launch
GROUP BY night;

-- Q5. On-time % night / day  -> 80.31% / 66.58%
SELECT night, 100.0 * AVG(on_time) AS on_time_pct
FROM cleaned_orders_since_launch
GROUP BY night;

-- Q6. Contribution margin per order, night / day
-- contribution already includes refund adjustment; night also bears the
-- fixed night store cost. -> night -24.36, day +94.88
-- (excl. refund adjustment: night -21.52, day +97.17)
SELECT night,
       COUNT(*) AS orders,
       AVG(contribution) AS margin_pre_store,
       AVG(contribution)
         - CASE WHEN night THEN 2060800.0 / 29343 ELSE 0 END
         AS margin_per_order_final
FROM cleaned_orders_since_launch
GROUP BY night;

-- Q7. City with most negative margin per night order -> Hyderabad -54.67
SELECT city, COUNT(*) AS night_orders,
       AVG(contribution) - (4 * 56 * 2300.0) / COUNT(*) AS margin_per_order_final
       -- 4 night stores per city x 56 nights x Rs2,300
FROM cleaned_orders_since_launch
WHERE night
GROUP BY city
ORDER BY margin_per_order_final
LIMIT 1;

-- Q8. Night repeat rate -> 85.72% (7687 of 8968 night customers, >=2 orders)
WITH per_customer AS (
  SELECT customer_id, COUNT(*) AS night_orders
  FROM cleaned_orders_since_launch
  WHERE night
  GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers,
       SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
       100.0 * AVG(CASE WHEN night_orders >= 2 THEN 1.0 ELSE 0.0 END)
         AS repeat_rate_pct
FROM per_customer;

-- Q9. Refund rate (refunded GMV as % of delivered GMV), night / day
-- -> night 2.72%, day 1.81% (refunds attributed to original night/day)
WITH delivered AS (
  SELECT night, SUM(gmv) AS delivered_gmv
  FROM cleaned_orders_since_launch GROUP BY night
),
refunds AS (
  SELECT o.night, -SUM(r.gmv) AS refunded_gmv_abs
  FROM cleaned_all_statuses r
  JOIN cleaned_all_statuses o ON o.order_id = r.base_id
  WHERE r.status = 'REFUNDED' AND o.since_launch
  GROUP BY o.night
)
SELECT d.night, r.refunded_gmv_abs, d.delivered_gmv,
       100.0 * r.refunded_gmv_abs / d.delivered_gmv AS refund_rate_pct
FROM delivered d JOIN refunds r USING (night);

-- Q10. Duplicate order rows removed -> 3702
-- (raw rows minus rows after dedupe on order_id, keeping the app copy;
--  only 1133 are exact full-row duplicates)
SELECT (SELECT COUNT(*) FROM raw_orders)
     - (SELECT COUNT(DISTINCT order_id) FROM raw_orders)
       AS duplicate_rows_removed;

-- Q11. Raw rows with UTC timestamps -> 102224
SELECT COUNT(*) AS raw_utc_rows
FROM raw_orders
WHERE source_system = 'legacy_pos';   -- trailing 'Z' in created_at

-- Q12. Night orders per assigned user, free delivery vs control (ITT)
-- -> 0.747 vs 0.650, lift +14.85%
WITH per_group AS (
  SELECT e.experiment_group,
         COUNT(DISTINCT e.customer_id) AS assigned_users,
         COUNT(o.order_id) AS night_orders
  FROM experiment_assignment e
  LEFT JOIN cleaned_orders_since_launch o
    ON o.customer_id = e.customer_id AND o.night
  GROUP BY e.experiment_group
)
SELECT experiment_group, assigned_users, night_orders,
       1.0 * night_orders / assigned_users AS orders_per_assigned_user
FROM per_group;
-- lift % = 100 * (free_per_user / control_per_user - 1) = 14.85
