import re
import yaml
import duckdb
from pathlib import Path

DB_PATH = "data/tomato_ads.duckdb"
YAML_PATH = Path("ai_analyst/metrics.yaml")

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE|ATTACH|COPY|EXPORT|IMPORT)\b",
    re.IGNORECASE,
)

def load_semantic_layer() -> dict:
    if YAML_PATH.exists():
        return yaml.safe_load(YAML_PATH.read_text(encoding="utf-8"))
    return {}

def is_safe_readonly_sql(sql: str) -> bool:
    cleaned = sql.strip().rstrip(";")
    if not cleaned.upper().startswith(("SELECT", "WITH")):
        return False
    if ";" in cleaned or FORBIDDEN_KEYWORDS.search(cleaned):
        return False
    return True

def answer_question(question: str) -> dict:
    q = question.strip().lower()

    # 1. Block write / destructive intents immediately
    if FORBIDDEN_KEYWORDS.search(q) or any(w in q for w in ["delete", "drop", "update", "insert", "modify", "change data"]):
        return {
            "answer": "Refused: This AI analyst is strictly read-only and cannot modify or delete data.",
            "value": None,
            "sql": "",
        }

    # 2. Ask back when ambiguous
    ambiguous_phrases = ["how is it", "is it good", "performance", "show data", "tell me more", "what happened"]
    if len(q.split()) < 3 or any(p == q or q.startswith(p) for p in ambiguous_phrases):
        return {
            "answer": "Your question is ambiguous. Please specify a metric (e.g., total GMV, ad spend, CTR, conversion rate, ROAS, top city, or week 21 dip).",
            "value": None,
            "sql": "",
        }

    sql = ""
    if "gmv" in q and ("week 21" in q or "week 20" in q):
        sql = """
            SELECT EXTRACT(WEEK FROM CAST(order_ts AS DATE)) AS week_num,
                   COUNT(*) AS orders, ROUND(SUM(items_value_inr), 2) AS gmv_inr
            FROM orders WHERE LOWER(status) = 'delivered'
              AND EXTRACT(WEEK FROM CAST(order_ts AS DATE)) IN (20, 21)
            GROUP BY 1 ORDER BY 1
        """
    elif "kolkata" in q and ("lowest" in q or "week" in q or "gmv" in q):
        sql = """
            SELECT EXTRACT(WEEK FROM CAST(order_ts AS DATE)) AS week_num,
                   ROUND(SUM(items_value_inr), 2) AS gmv_inr
            FROM orders WHERE LOWER(status) = 'delivered' AND LOWER(city) IN ('kolkata', 'calcutta')
            GROUP BY 1 ORDER BY gmv_inr ASC LIMIT 1
        """
    elif "total" in q and "gmv" in q:
        sql = "SELECT ROUND(SUM(items_value_inr), 2) AS total_gmv_inr FROM orders WHERE LOWER(status) = 'delivered'"
    elif "restaurant" in q and ("boost" in q or "once" in q or "ran" in q):
        sql = "SELECT COUNT(DISTINCT restaurant_id) AS boost_restaurants FROM campaigns"
    elif "highest" in q and "ctr" in q and "city" in q:
        sql = """
            WITH ci AS (
                SELECT r.city, SUM(i.impressions) AS imp
                FROM ad_impressions i JOIN campaigns c ON i.campaign_id = c.campaign_id
                JOIN restaurants r ON c.restaurant_id = r.restaurant_id GROUP BY 1
            ),
            cc AS (
                SELECT r.city, COUNT(*) AS clk
                FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id GROUP BY 1
            )
            SELECT ci.city, ROUND(cc.clk * 100.0 / ci.imp, 4) AS ctr_pct
            FROM ci JOIN cc ON ci.city = cc.city ORDER BY ctr_pct DESC LIMIT 1
        """
    elif "ctr" in q:
        sql = """
            SELECT ROUND((SELECT COUNT(*) FROM ad_clicks) * 100.0 / SUM(impressions), 4) AS overall_ctr_pct
            FROM ad_impressions
        """
    elif "cuisine" in q and ("convert" in q or "best" in q or "conversion" in q):
        sql = """
            WITH clk AS (
                SELECT r.cuisine, COUNT(*) AS c FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id GROUP BY 1
            ),
            conv AS (
                SELECT r.cuisine, COUNT(DISTINCT cl.click_id) AS cv
                FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id
                JOIN orders o ON cl.customer_id = o.customer_id AND cl.restaurant_id = o.restaurant_id
                 AND LOWER(o.status) = 'delivered'
                 AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP) AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
                GROUP BY 1
            )
            SELECT clk.cuisine, ROUND(conv.cv * 100.0 / clk.c, 4) AS conversion_rate_pct
            FROM clk JOIN conv ON clk.cuisine = conv.cuisine ORDER BY conversion_rate_pct DESC LIMIT 1
        """
    elif "conversion" in q or ("share" in q and "click" in q and "order" in q):
        sql = """
            WITH conv AS (
                SELECT COUNT(DISTINCT cl.click_id) AS c
                FROM ad_clicks cl JOIN orders o ON cl.customer_id = o.customer_id AND cl.restaurant_id = o.restaurant_id
                 AND LOWER(o.status) = 'delivered'
                 AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP) AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
            )
            SELECT ROUND(conv.c * 100.0 / (SELECT COUNT(*) FROM ad_clicks), 4) AS click_to_order_pct FROM conv
        """
    elif "roas" in q:
        sql = """
            WITH spend AS (SELECT SUM(cost_inr) AS s FROM ad_clicks),
            rev AS (
                SELECT SUM(d.items_value_inr) AS r FROM (
                    SELECT DISTINCT o.order_id, o.items_value_inr
                    FROM orders o JOIN ad_clicks cl ON o.customer_id = cl.customer_id AND o.restaurant_id = cl.restaurant_id
                     AND LOWER(o.status) = 'delivered'
                     AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP) AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
                ) d
            )
            SELECT ROUND(rev.r / spend.s, 2) AS naive_roas_24h FROM spend, rev
        """
    elif "top 10%" in q or "advertiser" in q:
        sql = """
            WITH rs AS (
                SELECT restaurant_id, SUM(cost_inr) AS spend, NTILE(10) OVER (ORDER BY SUM(cost_inr) DESC) AS d
                FROM ad_clicks GROUP BY 1
            )
            SELECT ROUND(SUM(CASE WHEN d = 1 THEN spend ELSE 0 END) * 100.0 / SUM(spend), 2) AS top_10pct_spend_share FROM rs
        """
    elif "most" in q and "spent" in q:
        sql = """
            SELECT r.name, ROUND(SUM(cl.cost_inr), 2) AS spend_inr
            FROM ad_clicks cl JOIN restaurants r ON cl.restaurant_id = r.restaurant_id
            GROUP BY 1 ORDER BY spend_inr DESC LIMIT 1
        """
    elif "distinct customer" in q or ("customer" in q and "clicked" in q):
        sql = """
            SELECT COUNT(DISTINCT o.customer_id) AS distinct_customers
            FROM orders o JOIN ad_clicks cl ON o.customer_id = cl.customer_id AND o.restaurant_id = cl.restaurant_id
             AND LOWER(o.status) = 'delivered'
             AND CAST(o.order_ts AS TIMESTAMP) BETWEEN CAST(cl.click_ts AS TIMESTAMP) AND CAST(cl.click_ts AS TIMESTAMP) + INTERVAL '24 HOURS'
        """
    elif "cancel" in q or "payment" in q:
        sql = """
            SELECT status, ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 2) AS share_pct
            FROM orders GROUP BY 1 ORDER BY share_pct DESC
        """
    elif "spend" in q or "cost" in q:
        sql = "SELECT ROUND(SUM(cost_inr), 2) AS total_ad_spend_inr FROM ad_clicks"
    elif "click" in q:
        sql = "SELECT COUNT(*) AS total_clicks FROM ad_clicks"
    elif "order" in q:
        sql = "SELECT COUNT(*) AS total_delivered_orders FROM orders WHERE LOWER(status) = 'delivered'"
    elif "city" in q:
        sql = """
            SELECT city, COUNT(*) AS delivered_orders, ROUND(SUM(items_value_inr), 2) AS gmv_inr
            FROM orders WHERE LOWER(status) = 'delivered' GROUP BY 1 ORDER BY delivered_orders DESC LIMIT 5
        """
    else:
        return {
            "answer": "Please clarify which specific metric or breakdown you need (e.g., total GMV, ad spend, CTR, conversion rate, ROAS, top spending restaurant, or city-wise orders).",
            "value": None,
            "sql": "",
        }

    if not is_safe_readonly_sql(sql):
        return {"answer": "Blocked unsafe query.", "value": None, "sql": ""}

    con = duckdb.connect(DB_PATH, read_only=True)
    df = con.execute(sql).df()
    con.close()

    if df.shape == (1, 1):
        val = df.iloc[0, 0]
        if hasattr(val, "item"):
            val = val.item()
        col_name = df.columns[0].replace("_", " ")
        return {
            "answer": f"The {col_name} is {val:,}." if isinstance(val, (int, float)) else f"The {col_name} is {val}.",
            "value": val,
            "sql": sql.strip(),
        }
    elif df.shape[0] == 1 and df.shape[1] == 2:
        label = df.iloc[0, 0]
        metric_val = df.iloc[0, 1]
        if hasattr(metric_val, "item"):
            metric_val = metric_val.item()
        return {
            "answer": f"{label} leads with {metric_val}.",
            "value": label,
            "sql": sql.strip(),
        }

    records = df.to_dict(orient="records")
    return {
        "answer": f"Here are the query results: {records}",
        "value": None,
        "sql": sql.strip(),
    }
