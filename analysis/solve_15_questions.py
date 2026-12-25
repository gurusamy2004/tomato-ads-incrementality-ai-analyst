import duckdb

con = duckdb.connect("data/tomato_ads.duckdb", read_only=True)

queries = {
    "Q1_Total_GMV_Delivered": """
        SELECT ROUND(SUM(items_value_inr), 2) AS total_gmv_inr,
               ROUND(SUM(items_value_inr + delivery_fee_inr - discount_inr), 2) AS net_paid_gmv
        FROM orders WHERE LOWER(status) = 'delivered'
    """,
    "Q2_Restaurants_Ran_Boost": """
        SELECT COUNT(DISTINCT restaurant_id) AS boost_restaurants,
               (SELECT COUNT(*) FROM restaurants) AS total_restaurants
        FROM campaigns
    """,
    "Q3_Overall_CTR": """
        SELECT (SELECT COUNT(*) FROM ad_clicks) AS total_clicks,
               SUM(impressions) AS total_impressions,
               SUM(viewable_impressions) AS viewable_impressions,
               ROUND((SELECT COUNT(*) FROM ad_clicks) * 100.0 / SUM(impressions), 4) AS ctr_pct,
               ROUND((SELECT COUNT(*) FROM ad_clicks) * 100.0 / SUM(viewable_impressions), 4) AS viewable_ctr_pct
        FROM ad_impressions
    """,
    "Q4_Click_to_Order_Share": """
        WITH converted_clicks AS (
            SELECT DISTINCT cl.click_id
            FROM ad_clicks cl
            JOIN orders o
              ON cl.customer_id = o.customer_id
             AND cl.restaurant_id = o.restaurant_id
             AND LOWER(o.status) = 'delivered'
             AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP)
                 AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
        )
        SELECT COUNT(*) AS converted_clicks,
               (SELECT COUNT(*) FROM ad_clicks) AS total_clicks,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM ad_clicks), 4) AS click_cvr_pct
        FROM converted_clicks
    """,
    "Q5_Total_Ad_Spend": """
        SELECT ROUND(SUM(cost_inr), 2) AS total_ad_spend_inr FROM ad_clicks
    """,
    "Q6_Sales_ROAS_Check": """
        WITH spend AS (SELECT SUM(cost_inr) AS s FROM ad_clicks),
        rev_24h AS (
            SELECT SUM(d.items_value_inr) AS r24 FROM (
                SELECT DISTINCT o.order_id, o.items_value_inr
                FROM orders o JOIN ad_clicks cl
                  ON o.customer_id = cl.customer_id AND o.restaurant_id = cl.restaurant_id
                 AND LOWER(o.status) = 'delivered'
                 AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP) AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
            ) d
        ),
        rev_7d AS (
            SELECT SUM(d.items_value_inr) AS r7d FROM (
                SELECT DISTINCT o.order_id, o.items_value_inr
                FROM orders o JOIN ad_clicks cl
                  ON o.customer_id = cl.customer_id AND o.restaurant_id = cl.restaurant_id
                 AND LOWER(o.status) = 'delivered'
                 AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP) AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '7 DAYS'
            ) d
        ),
        rev_any_click_user AS (
            SELECT SUM(o.items_value_inr) AS r_all
            FROM orders o
            WHERE LOWER(o.status) = 'delivered'
              AND EXISTS (SELECT 1 FROM ad_clicks cl WHERE cl.customer_id = o.customer_id AND cl.restaurant_id = o.restaurant_id)
        )
        SELECT ROUND(rev_24h.r24 / spend.s, 2) AS roas_24h,
               ROUND(rev_7d.r7d / spend.s, 2) AS roas_7d,
               ROUND(rev_any_click_user.r_all / spend.s, 2) AS roas_any_match
        FROM spend, rev_24h, rev_7d, rev_any_click_user
    """,
    "Q7_Highest_CTR_City": """
        WITH city_imp AS (
            SELECT r.city, SUM(i.impressions) AS imp
            FROM ad_impressions i JOIN campaigns c ON i.campaign_id = c.campaign_id
            JOIN restaurants r ON c.restaurant_id = r.restaurant_id
            GROUP BY 1
        ),
        city_clk AS (
            SELECT r.city, COUNT(cl.click_id) AS clk
            FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id
            GROUP BY 1
        )
        SELECT ci.city, cc.clk, ci.imp, ROUND(cc.clk * 100.0 / ci.imp, 4) AS ctr_pct
        FROM city_imp ci JOIN city_clk cc ON ci.city = cc.city
        ORDER BY ctr_pct DESC
    """,
    "Q8_Best_Converting_Cuisine": """
        WITH cui_clk AS (
            SELECT r.cuisine, COUNT(cl.click_id) AS clicks
            FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id
            GROUP BY 1
        ),
        cui_conv AS (
            SELECT r.cuisine, COUNT(DISTINCT cl.click_id) AS conv_clicks
            FROM ad_clicks cl
            JOIN restaurants r ON cl.restaurant_id = r.restaurant_id
            JOIN orders o ON cl.customer_id = o.customer_id AND cl.restaurant_id = o.restaurant_id
             AND LOWER(o.status) = 'delivered'
             AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP) AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
            GROUP BY 1
        )
        SELECT a.cuisine, a.clicks, b.conv_clicks, ROUND(b.conv_clicks * 100.0 / a.clicks, 4) AS cvr_pct
        FROM cui_clk a JOIN cui_conv b ON a.cuisine = b.cuisine
        ORDER BY cvr_pct DESC
    """,
    "Q9_Post_Launch_AOV": """
        WITH first_launch AS (
            SELECT restaurant_id, MIN(CAST(start_date AS DATE)) AS launch_dt FROM campaigns GROUP BY 1
        )
        SELECT CASE WHEN fl.restaurant_id IS NOT NULL THEN 'Boost Restaurant' ELSE 'Non-Boost Restaurant' END AS grp,
               COUNT(*) AS orders,
               ROUND(AVG(o.items_value_inr), 2) AS avg_order_value
        FROM orders o
        LEFT JOIN first_launch fl ON o.restaurant_id = fl.restaurant_id AND CAST(o.order_ts AS DATE) >= fl.launch_dt
        WHERE LOWER(o.status) = 'delivered'
        GROUP BY 1
    """,
    "Q10_Kolkata_Lowest_Week": """
        WITH kol_wk AS (
            SELECT DATE_TRUNC('week', CAST(order_ts AS DATE)) AS wk,
                   EXTRACT(WEEK FROM CAST(order_ts AS DATE)) AS wk_num,
                   COUNT(*) AS orders,
                   ROUND(SUM(items_value_inr), 2) AS gmv
            FROM orders
            WHERE LOWER(status) = 'delivered' AND LOWER(city) = 'kolkata'
            GROUP BY 1, 2
        )
        SELECT *, ROUND(gmv - LAG(gmv) OVER (ORDER BY wk), 2) AS diff_from_prev_wk
        FROM kol_wk ORDER BY gmv ASC LIMIT 5
    """,
    "Q11_Cancelled_and_Payment_Failed": """
        SELECT status, COUNT(*) AS cnt,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 4) AS pct
        FROM orders GROUP BY 1
    """,
    "Q12_Top_Spending_Restaurant": """
        SELECT cl.restaurant_id, r.name, r.city, COUNT(*) AS clicks, ROUND(SUM(cl.cost_inr), 2) AS total_spend
        FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id
        GROUP BY 1, 2, 3 ORDER BY total_spend DESC LIMIT 3
    """,
    "Q13_Top_10pct_Advertisers_Share": """
        WITH rest_spend AS (
            SELECT restaurant_id, SUM(cost_inr) AS spend,
                   NTILE(10) OVER (ORDER BY SUM(cost_inr) DESC) AS decile
            FROM ad_clicks GROUP BY 1
        )
        SELECT ROUND(SUM(CASE WHEN decile = 1 THEN spend ELSE 0 END) * 100.0 / SUM(spend), 2) AS top_10pct_spend_share,
               COUNT(CASE WHEN decile = 1 THEN 1 END) AS top_10pct_count,
               COUNT(*) AS total_advertisers
        FROM rest_spend
    """,
    "Q14_All_India_Week21_vs_Week20": """
        SELECT EXTRACT(WEEK FROM CAST(order_ts AS DATE)) AS wk_num,
               MIN(CAST(order_ts AS DATE)) AS start_dt,
               COUNT(*) AS orders,
               ROUND(SUM(items_value_inr), 2) AS gmv
        FROM orders
        WHERE LOWER(status) = 'delivered'
          AND EXTRACT(WEEK FROM CAST(order_ts AS DATE)) IN (20, 21)
        GROUP BY 1 ORDER BY 1
    """,
    "Q15_Distinct_Customers_Click_And_Order": """
        SELECT COUNT(DISTINCT o.customer_id) AS distinct_customers_24h
        FROM orders o
        JOIN ad_clicks cl
          ON o.customer_id = cl.customer_id
         AND o.restaurant_id = cl.restaurant_id
         AND LOWER(o.status) = 'delivered'
         AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP)
             AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
    """
}

for name, q in queries.items():
    print(f"\n=== {name} ===")
    print(con.execute(q).df().to_string(index=False))

con.close()
