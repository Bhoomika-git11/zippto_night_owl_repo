-- DuckDB. Run through build.py (expects the raw CSVs in ./raw)
CREATE OR REPLACE TABLE raw_orders AS SELECT * FROM read_csv('raw/orders.csv', header=true,
  types={'created_at':'VARCHAR','promo_code':'VARCHAR'});

-- Step 1: IST timestamps (legacy_pos is UTC, ISO 'Z'; app is already IST) and one spelling per city
CREATE OR REPLACE VIEW std AS
SELECT * EXCLUDE(city, created_at),
  CASE lower(trim(city)) WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z' THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
       ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ts_ist
FROM raw_orders;

-- Step 2: one row per order_id (refund rows carry their own id, <order_id>-R)
CREATE OR REPLACE TABLE dedup AS SELECT * FROM std
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system) = 1;

-- Step 3: delivered, non-test orders; refunds attached to the ORIGINAL order (its time, city, night flag)
CREATE OR REPLACE TABLE orders AS
WITH r AS (SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund FROM dedup
           WHERE status='REFUNDED' AND NOT is_test GROUP BY 1),
base AS (SELECT d.order_id, d.customer_id, d.store_id, d.city, d.ts_ist,
    CAST(ts_ist AS DATE) AS order_date, hour(ts_ist) AS hr, hour(ts_ist)<4 AS is_night,
    ts_ist >= TIMESTAMP '2026-09-28' AS since_launch,
    CAST(floor(date_diff('day', DATE '2026-08-03', CAST(ts_ist AS DATE))/7) AS INT)+1 AS week,
    gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes,
    delivered_minutes <= promised_minutes AS on_time, coalesce(r.refund,0) AS refund
  FROM dedup d LEFT JOIN r USING(order_id)
  WHERE d.status='DELIVERED' AND NOT d.is_test),
-- Night store cost: every night-enabled store, every night since launch
store_nights AS (SELECT s.store_id, s.city, CAST(n.generate_series AS DATE) AS order_date
  FROM read_csv('raw/stores.csv') s,
       generate_series(TIMESTAMP '2026-09-28', (SELECT max(CAST(order_date AS TIMESTAMP)) FROM base), INTERVAL 1 DAY) n
  WHERE s.night_enabled),
cnt AS (SELECT store_id, order_date, count(*) n FROM base WHERE is_night AND since_launch GROUP BY ALL)
SELECT b.*, coalesce(e.experiment_group,'unassigned') AS grp,
  CAST(0.22*(gmv-discount)+delivery_fee AS DOUBLE) AS net_revenue, c.rider_cost_per_order AS rider_cost, CAST(7 AS DOUBLE) AS packaging,
  CASE WHEN is_night AND since_launch THEN 2300.0/cnt.n ELSE 0 END::DOUBLE AS store_cost
FROM base b
JOIN read_csv('raw/cost_rider_by_hour.csv') c ON c.hour=b.hr
LEFT JOIN read_csv('raw/experiment_assignment.csv') e USING(customer_id)
LEFT JOIN cnt USING(store_id, order_date);
ALTER TABLE orders ADD COLUMN cm DOUBLE; UPDATE orders SET cm=net_revenue-rider_cost-packaging-store_cost;

-- Store-nights with no orders still cost Rs 2,300
CREATE OR REPLACE TABLE empty_store_nights AS
SELECT s.store_id, s.city, CAST(n.generate_series AS DATE) AS order_date, 2300.0 AS store_cost
FROM read_csv('raw/stores.csv') s,
     generate_series(TIMESTAMP '2026-09-28', (SELECT max(CAST(order_date AS TIMESTAMP)) FROM orders), INTERVAL 1 DAY) n
WHERE s.night_enabled AND NOT EXISTS (SELECT 1 FROM orders o WHERE o.store_id=s.store_id
   AND o.order_date=CAST(n.generate_series AS DATE) AND o.is_night);
