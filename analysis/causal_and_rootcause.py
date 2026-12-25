import duckdb

con = duckdb.connect("data/tomato_ads.duckdb", read_only=True)

print("=== M3: STAGGERED ROLLOUT BY CITY (FIRST LAUNCH DATE) ===")
print(con.execute("""
    SELECT r.city, MIN(CAST(c.start_date AS DATE)) AS first_ad_date,
           COUNT(DISTINCT c.restaurant_id) AS boost_rests
    FROM campaigns c JOIN restaurants r ON c.restaurant_id = r.restaurant_id
    GROUP BY 1 ORDER BY 2
""").df().to_string(index=False))

print("\n=== M3: MONTHLY ORDERS BY CITY COHORT (EARLY 4 CITIES VS LATE 5 CITIES) ===")
print(con.execute("""
    WITH city_launch AS (
        SELECT r.city, MIN(CAST(c.start_date AS DATE)) AS launch_dt,
               CASE WHEN MIN(CAST(c.start_date AS DATE)) <= DATE '2026-04-15' THEN 'Early_4_Cities' ELSE 'Late_5_Cities' END AS cohort
        FROM campaigns c JOIN restaurants r ON c.restaurant_id = r.restaurant_id
        GROUP BY 1
    )
    SELECT DATE_TRUNC('month', CAST(o.order_ts AS DATE)) AS mth,
           cl.cohort,
           COUNT(*) AS delivered_orders,
           ROUND(SUM(o.items_value_inr), 2) AS gmv
    FROM orders o JOIN city_launch cl ON o.city = cl.city
    WHERE LOWER(o.status) = 'delivered'
    GROUP BY 1, 2 ORDER BY 1, 2
""").df().to_string(index=False))

print("\n=== M4: WEEK 21 DIP BY CITY (WEEK 20 VS WEEK 21) ===")
print(con.execute("""
    SELECT city,
           EXTRACT(WEEK FROM CAST(order_ts AS DATE)) AS wk,
           COUNT(*) AS orders,
           ROUND(SUM(items_value_inr), 2) AS gmv,
           ROUND(AVG(items_value_inr), 2) AS aov
    FROM orders
    WHERE LOWER(status) = 'delivered'
      AND EXTRACT(WEEK FROM CAST(order_ts AS DATE)) IN (20, 21)
    GROUP BY 1, 2 ORDER BY 1, 2
""").df().to_string(index=False))

print("\n=== M4: WEEK 21 DRILL-DOWN (SESSIONS, RAIN, FESTIVAL, PLATFORM, APP_VERSION) ===")
print(con.execute("""
    SELECT city, EXTRACT(WEEK FROM date) AS wk,
           SUM(app_opens) AS app_opens, SUM(sessions) AS sessions
    FROM sessions
    WHERE EXTRACT(WEEK FROM date) IN (20, 21)
    GROUP BY 1, 2 ORDER BY 1, 2
""").df().to_string(index=False))

print(con.execute("""
    SELECT city, EXTRACT(WEEK FROM date) AS wk,
           ROUND(SUM(rain_mm), 1) AS total_rain, MAX(is_festival) AS has_fest
    FROM calendar
    WHERE EXTRACT(WEEK FROM date) IN (20, 21)
    GROUP BY 1, 2 ORDER BY 1, 2
""").df().to_string(index=False))

print(con.execute("""
    SELECT city, platform, app_version,
           EXTRACT(WEEK FROM CAST(order_ts AS DATE)) AS wk,
           COUNT(*) AS orders
    FROM orders
    WHERE LOWER(status) = 'delivered'
      AND EXTRACT(WEEK FROM CAST(order_ts AS DATE)) IN (20, 21)
    GROUP BY 1, 2, 3, 4 ORDER BY 1, 4, 2, 3
""").df().to_string(index=False))

con.close()
