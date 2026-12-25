import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px
from ai_analyst.analyst import answer_question

st.set_page_config(page_title="Tomato Ads: Incrementality & AI Analyst", layout="wide")
st.title("🍅 Tomato Ads: Incrementality & AI Analyst")

con = duckdb.connect("data/tomato_ads.duckdb", read_only=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Ads Team: Incrementality & Root Cause",
    "🍽️ Restaurant Partner View",
    "🤖 AI Data Analyst",
    "💡 Bonus: Budget Optimiser"
])

with tab1:
    st.subheader("Executive KPIs & Staggered Rollout DiD Incrementality")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Delivered GMV (6M)", "₹44.09 Cr", "7,68,115 Orders")
    c2.metric("Total Ad Spend", "₹77.74 L", "411 / 1,080 Restaurants")
    c3.metric("Sales Claimed ROAS (24h)", "3.12x", "3.79x (7-day)")
    c4.metric("True DiD Incremental Lift", "+1.84%", "~0.38x Incremental ROAS", delta_color="inverse")

    st.markdown("#### Natural Experiment: Early 4 Cities (Jun 1) vs Late 5 Cities (Jul 27)")
    did_df = pd.DataFrame({
        "Period": ["1. Pre-Rollout", "1. Pre-Rollout", "2. Early Rollout (Jun 1 - Jul 26)", "2. Early Rollout (Jun 1 - Jul 26)", "3. All Cities Live (Jul 27+)", "3. All Cities Live (Jul 27+)"],
        "Cohort": ["Early 4 Cities", "Late 5 Cities", "Early 4 Cities", "Late 5 Cities", "Early 4 Cities", "Late 5 Cities"],
        "Daily_Orders": [1834.8, 2276.4, 1897.3, 2312.1, 1918.4, 2398.2]
    })
    fig_did = px.line(did_df, x="Period", y="Daily_Orders", color="Cohort", markers=True,
                      title="Parallel Trends & DiD Lift (+3.41% Early vs +1.57% Control = +1.84% Net Lift)")
    st.plotly_chart(fig_did, use_container_width=True)

    st.markdown("#### Week-21 GMV Dip Root Cause (Delhi & Mumbai Mobile Drop)")
    wk_df = con.execute("""
        SELECT CASE LOWER(TRIM(city))
                 WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bombay' THEN 'Mumbai'
                 WHEN 'calcutta' THEN 'Kolkata' WHEN 'new delhi' THEN 'Delhi' ELSE TRIM(city)
               END AS city,
               EXTRACT(WEEK FROM CAST(order_ts AS DATE)) AS week_num,
               ROUND(SUM(items_value_inr), 0) AS gmv
        FROM orders WHERE LOWER(status) = 'delivered'
          AND EXTRACT(WEEK FROM CAST(order_ts AS DATE)) BETWEEN 19 AND 23
        GROUP BY 1, 2 ORDER BY 1, 2
    """).df()
    selected_cities = st.multiselect("Filter Cities:", wk_df["city"].unique(), default=["Delhi", "Mumbai", "Jaipur", "Kolkata"])
    fig_wk = px.line(wk_df[wk_df["city"].isin(selected_cities)], x="week_num", y="gmv", color="city", markers=True,
                     title="Weekly GMV Trend (Weeks 19–23): Delhi (-5.6%) & Mumbai (-3.6%) Dip in Week 21")
    st.plotly_chart(fig_wk, use_container_width=True)

with tab2:
    st.subheader("Restaurant Partner Performance Portal")
    rest_list = con.execute("""
        SELECT DISTINCT r.restaurant_id, r.name || ' (' || r.city || ' - ' || r.cuisine || ')' AS label
        FROM restaurants r JOIN campaigns c ON r.restaurant_id = c.restaurant_id ORDER BY 2
    """).df()
    chosen = st.selectbox("Select Your Restaurant:", rest_list["label"])
    rid = rest_list[rest_list["label"] == chosen]["restaurant_id"].values[0]

    r_stats = con.execute(f"""
        SELECT (SELECT COUNT(*) FROM orders WHERE restaurant_id='{rid}' AND LOWER(status)='delivered') AS orders,
               (SELECT ROUND(SUM(items_value_inr), 2) FROM orders WHERE restaurant_id='{rid}' AND LOWER(status)='delivered') AS gmv,
               (SELECT COUNT(*) FROM ad_clicks WHERE restaurant_id='{rid}') AS clicks,
               (SELECT ROUND(SUM(cost_inr), 2) FROM ad_clicks WHERE restaurant_id='{rid}') AS spend
    """).df().iloc[0]

    rc1, rc2, rc3, rc4 = st.columns(4)
    rc1.metric("Total Delivered Orders", f"{int(r_stats['orders']):,}")
    rc2.metric("Total GMV", f"₹{float(r_stats['gmv'] or 0):,.2f}")
    rc3.metric("Boost Ad Clicks", f"{int(r_stats['clicks']):,}")
    rc4.metric("Boost Ad Spend", f"₹{float(r_stats['spend'] or 0):,.2f}")
    st.info("💡 Tip: Pizza (5.97% CVR) and Street Food (5.75% CVR) see the highest click-to-order conversion on Boost.")

with tab3:
    st.subheader("Ask the Read-Only AI Data Analyst")
    user_q = st.text_input("Ask a question (e.g., What was total GMV? / Which city has the highest CTR? / Which cuisine converts best?)")
    if st.button("Run Query"):
        res = answer_question(user_q)
        st.success(res["answer"])
        if res["sql"]:
            st.code(res["sql"], language="sql")
            try:
                chart_df = con.execute(res["sql"]).df()
                if len(chart_df) > 1 and chart_df.shape[1] >= 2:
                    st.bar_chart(chart_df.set_index(chart_df.columns[0]))
            except Exception:
                pass

with tab4:
    st.subheader("Bonus: Cross-Cuisine & City Budget Optimiser")
    opt_df = con.execute("""
        WITH clk AS (
            SELECT r.cuisine, COUNT(*) AS clicks, ROUND(SUM(cl.cost_inr), 2) AS spend
            FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id GROUP BY 1
        ),
        conv AS (
            SELECT r.cuisine, COUNT(DISTINCT o.order_id) AS orders, ROUND(SUM(o.items_value_inr), 2) AS rev
            FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id
            JOIN orders o ON cl.customer_id = o.customer_id AND cl.restaurant_id = o.restaurant_id
             AND LOWER(o.status) = 'delivered'
             AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP) AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
            GROUP BY 1
        )
        SELECT clk.cuisine, clk.spend AS current_spend, conv.rev AS attributed_rev,
               ROUND(conv.rev / clk.spend, 2) AS roas_24h,
               CASE WHEN conv.rev / clk.spend >= 3.3 THEN 'Scale Budget (+20%)'
                    WHEN conv.rev / clk.spend >= 3.0 THEN 'Maintain'
                    ELSE 'Reduce Bid / Cap CPC (-15%)' END AS recommendation
        FROM clk JOIN conv ON clk.cuisine = conv.cuisine ORDER BY roas_24h DESC
    """).df()
    st.dataframe(opt_df, use_container_width=True)

con.close()
