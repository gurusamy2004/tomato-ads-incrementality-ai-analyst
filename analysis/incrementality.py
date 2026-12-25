import duckdb

con = duckdb.connect("data/tomato_ads.duckdb", read_only=True)

print("--- 1. ORDER STATUS & REVENUE SUMMARY ---")
print(con.execute("""
    SELECT status, COUNT(*) AS orders, ROUND(SUM(items_value_inr), 2) AS gmv_inr
    FROM orders GROUP BY status
""").df())

print("\n--- 2. AD SPEND & CLICKS BY OBJECTIVE ---")
print(con.execute("""
    SELECT c.objective, COUNT(DISTINCT c.campaign_id) AS campaigns,
           ROUND(AVG(c.cpc_bid_inr), 2) AS avg_cpc_bid,
           COUNT(cl.click_id) AS total_clicks, ROUND(SUM(cl.cost_inr), 2) AS total_spend_inr
    FROM campaigns c
    LEFT JOIN ad_clicks cl ON c.campaign_id = cl.campaign_id
    GROUP BY 1
""").df())

print("\n--- 3. LAST-TOUCH ATTRIBUTED ORDERS (24-HOUR CLICK WINDOW) ---")
print(con.execute("""
    WITH valid_orders AS (
        SELECT * FROM orders WHERE LOWER(status) = 'delivered'
    ),
    attributed AS (
        SELECT DISTINCT o.order_id, o.items_value_inr
        FROM valid_orders o
        JOIN ad_clicks cl
          ON o.customer_id = cl.customer_id
         AND o.restaurant_id = cl.restaurant_id
         AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP)
             AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
    )
    SELECT (SELECT COUNT(*) FROM valid_orders) AS total_valid_orders,
           COUNT(*) AS attributed_orders,
           ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM valid_orders), 2) AS attributed_pct,
           ROUND(SUM(items_value_inr), 2) AS attributed_gmv_inr
    FROM attributed
""").df())

print("\n--- 4. ACTIVE AD DAYS VS NON-AD DAYS ---")
print(con.execute("""
    WITH daily_orders AS (
        SELECT restaurant_id, CAST(order_ts AS DATE) AS dt, COUNT(*) AS orders, SUM(items_value_inr) AS gmv
        FROM orders WHERE LOWER(status) = 'delivered'
        GROUP BY 1, 2
    ),
    rest_campaign_days AS (
        SELECT DISTINCT r.restaurant_id, cal.date AS dt,
               CASE WHEN c.campaign_id IS NOT NULL THEN 1 ELSE 0 END AS has_active_ad
        FROM restaurants r
        CROSS JOIN (SELECT DISTINCT date FROM calendar) cal
        LEFT JOIN campaigns c
          ON r.restaurant_id = c.restaurant_id
         AND cal.date BETWEEN CAST(c.start_date AS DATE) AND CAST(c.end_date AS DATE)
    )
    SELECT has_active_ad,
           COUNT(*) AS restaurant_days,
           ROUND(AVG(COALESCE(d.orders, 0)), 3) AS avg_daily_orders,
           ROUND(AVG(COALESCE(d.gmv, 0)), 2) AS avg_daily_gmv
    FROM rest_campaign_days rcd
    LEFT JOIN daily_orders d ON rcd.restaurant_id = d.restaurant_id AND rcd.dt = d.dt
    GROUP BY 1 ORDER BY 1
""").df())

con.close()
