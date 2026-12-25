import streamlit as st
import duckdb
import plotly.express as px
from ai_analyst.analyst import answer_question

st.set_page_config(page_title="Tomato Ads Analytics", layout="wide")
st.title("Tomato Ads: Incrementality & AI Analyst")

con = duckdb.connect("data/tomato_ads.duckdb", read_only=True)

tab1, tab2 = st.tabs(["📊 Incrementality Analysis", "🤖 AI Data Analyst"])

with tab1:
    col1, col2, col3 = st.columns(3)
    delivered = con.execute("SELECT COUNT(*) FROM orders WHERE LOWER(status)='delivered'").fetchone()[0]
    spend = con.execute("SELECT ROUND(SUM(cost_inr), 2) FROM ad_clicks").fetchone()[0]
    clicks = con.execute("SELECT COUNT(*) FROM ad_clicks").fetchone()[0]

    col1.metric("Delivered Orders", f"{delivered:,}")
    col2.metric("Total Ad Spend (INR)", f"₹{spend:,.2f}")
    col3.metric("Total Ad Clicks", f"{clicks:,}")

    st.subheader("Active Ad Days vs Non-Ad Days (Daily Average Orders)")
    diff_df = con.execute("""
        WITH daily_orders AS (
            SELECT restaurant_id, CAST(order_ts AS DATE) AS dt, COUNT(*) AS orders, SUM(items_value_inr) AS gmv
            FROM orders WHERE LOWER(status) = 'delivered'
            GROUP BY 1, 2
        ),
        rest_campaign_days AS (
            SELECT DISTINCT r.restaurant_id, cal.date AS dt,
                   CASE WHEN c.campaign_id IS NOT NULL THEN 'Active Ad Day' ELSE 'Non-Ad Day' END AS ad_status
            FROM restaurants r
            CROSS JOIN (SELECT DISTINCT date FROM calendar) cal
            LEFT JOIN campaigns c
              ON r.restaurant_id = c.restaurant_id
             AND cal.date BETWEEN CAST(c.start_date AS DATE) AND CAST(c.end_date AS DATE)
        )
        SELECT ad_status,
               ROUND(AVG(COALESCE(d.orders, 0)), 3) AS avg_daily_orders,
               ROUND(AVG(COALESCE(d.gmv, 0)), 2) AS avg_daily_gmv
        FROM rest_campaign_days rcd
        LEFT JOIN daily_orders d ON rcd.restaurant_id = d.restaurant_id AND rcd.dt = d.dt
        GROUP BY 1
    """).df()

    fig = px.bar(diff_df, x="ad_status", y="avg_daily_orders", color="ad_status", text_auto=True)
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Ask a Read-Only Question")
    user_q = st.text_input("Example: What is the total ad spend? / Show orders by city")
    if st.button("Ask"):
        res = answer_question(user_q)
        st.write("**Answer:**", res["answer"])
        if res["sql"]:
            st.code(res["sql"], language="sql")

con.close()