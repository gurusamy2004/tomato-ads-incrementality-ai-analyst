import duckdb

con = duckdb.connect("data/tomato_ads.duckdb", read_only=True)

con.execute("""
CREATE OR REPLACE TEMP VIEW orders_clean AS
SELECT *,
       CASE LOWER(TRIM(city))
           WHEN 'bangalore' THEN 'Bengaluru'
           WHEN 'bombay' THEN 'Mumbai'
           WHEN 'calcutta' THEN 'Kolkata'
           WHEN 'new delhi' THEN 'Delhi'
           ELSE TRIM(city)
       END AS clean_city
FROM orders;
""")

print("=== Q8: BEST CONVERTING CUISINE ===")
print(con.execute("""
    WITH cui_clk AS (
        SELECT r.cuisine, COUNT(cl.click_id) AS clicks
        FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id
        GROUP BY 1
    ),
    cui_conv AS (
        SELECT r.cuisine, COUNT(DISTINCT cl.click_id) AS conv_clicks
        FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id
        JOIN orders_clean o ON cl.customer_id = o.customer_id AND cl.restaurant_id = o.restaurant_id
         AND LOWER(o.status) = 'delivered'
         AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP) AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
        GROUP BY 1
    )
    SELECT a.cuisine, a.clicks, b.conv_clicks, ROUND(b.conv_clicks * 100.0 / a.clicks, 4) AS cvr_pct
    FROM cui_clk a JOIN cui_conv b ON a.cuisine = b.cuisine ORDER BY cvr_pct DESC
""").df().to_string(index=False))

print("\n=== M3: DiD COHORT PERIOD ORDERS & GMV ===")
print(con.execute("""
    SELECT CASE WHEN clean_city IN ('Bengaluru', 'Pune', 'Hyderabad', 'Chennai') THEN 'Early_4' ELSE 'Late_5' END AS cohort,
           CASE WHEN CAST(order_ts AS DATE) < DATE '2026-06-01' THEN '1_Pre_Rollout'
                WHEN CAST(order_ts AS DATE) < DATE '2026-07-27' THEN '2_Early_Only (Jun1-Jul26)'
                ELSE '3_All_Cities_Live (Jul27+)' END AS period,
           COUNT(DISTINCT CAST(order_ts AS DATE)) AS days,
           COUNT(*) AS orders,
           ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT CAST(order_ts AS DATE)), 1) AS daily_orders,
           ROUND(SUM(items_value_inr) / COUNT(DISTINCT CAST(order_ts AS DATE)), 2) AS daily_gmv
    FROM orders_clean WHERE LOWER(status) = 'delivered'
    GROUP BY 1, 2 ORDER BY 2, 1
""").df().to_string(index=False))

print("\n=== M4: WEEK 21 SESSIONS & APP VERSION IN DELHI & MUMBAI ===")
print(con.execute("""
    SELECT city, app_version, EXTRACT(WEEK FROM date) AS wk, SUM(sessions) AS sess
    FROM sessions
    WHERE EXTRACT(WEEK FROM date) IN (20, 21) AND city IN ('Delhi', 'Mumbai', 'Bengaluru')
    GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
""").df().to_string(index=False))

print(con.execute("""
    SELECT clean_city, platform, app_version, EXTRACT(WEEK FROM CAST(order_ts AS DATE)) AS wk, COUNT(*) AS orders
    FROM orders_clean
    WHERE LOWER(status) = 'delivered' AND EXTRACT(WEEK FROM CAST(order_ts AS DATE)) IN (20, 21)
      AND clean_city IN ('Delhi', 'Mumbai')
    GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4
""").df().to_string(index=False))

con.close()
