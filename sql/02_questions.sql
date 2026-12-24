-- Q1
SELECT count(*) FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg(is_night::INT),2) FROM orders WHERE since_launch;
-- Q4
SELECT is_night, round(avg(gmv),2) FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT is_night, round(100.0*avg(on_time::INT),2) FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6
SELECT is_night, round((sum(cm) - CASE WHEN is_night THEN (SELECT coalesce(sum(store_cost),0) FROM empty_store_nights) ELSE 0 END)/count(*),2) cm_per_order
FROM orders WHERE since_launch GROUP BY is_night ORDER BY 1 DESC;
-- Q7
WITH e AS (SELECT city, sum(store_cost) c FROM empty_store_nights GROUP BY 1)
SELECT city, round((sum(cm)-coalesce(any_value(e.c),0))/count(*),2) cm FROM orders LEFT JOIN e USING(city)
WHERE since_launch AND is_night GROUP BY city ORDER BY cm;
-- Q8
SELECT round(100.0*avg((n>=2)::INT),2), count(*) FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1);
-- Q9
SELECT is_night, round(100*sum(refund)/sum(gmv),3) FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM raw_orders)-(SELECT count(*) FROM dedup);
-- Q11
SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT experiment_group g, count(*) users FROM read_csv('raw/experiment_assignment.csv') GROUP BY 1),
n AS (SELECT grp g, count(*) orders FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT g, users, orders, round(orders*1.0/users,4) per_user FROM u JOIN n USING(g) ORDER BY g DESC;
