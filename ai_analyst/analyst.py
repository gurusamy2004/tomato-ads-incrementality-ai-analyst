import re
import duckdb

DB_PATH = "data/tomato_ads.duckdb"

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE|ATTACH|COPY|EXPORT|IMPORT)\b",
    re.IGNORECASE,
)

def is_safe_readonly_sql(sql: str) -> bool:
    cleaned = sql.strip().rstrip(";")
    if not cleaned.upper().startswith(("SELECT", "WITH")):
        return False
    if ";" in cleaned or FORBIDDEN_KEYWORDS.search(cleaned):
        return False
    return True

def answer_question(question: str) -> dict:
    q = question.strip().lower()

    if len(q.split()) < 3 or any(word in q for word in ["best", "good", "performance", "how is it"]):
        if not any(k in q for k in ["order", "spend", "click", "revenue", "gmv", "city", "campaign", "incremental"]):
            return {
                "answer": "Your question is a bit ambiguous. Could you specify which metric you want (e.g., total orders, ad spend, attributed GMV, or city-wise revenue)?",
                "value": None,
                "sql": "",
            }

    sql = ""
    if "total" in q and "order" in q:
        sql = "SELECT COUNT(*) AS total_delivered_orders FROM orders WHERE LOWER(status) = 'delivered'"
    elif "spend" in q or "cost" in q:
        sql = "SELECT ROUND(SUM(cost_inr), 2) AS total_ad_spend_inr FROM ad_clicks"
    elif "click" in q:
        sql = "SELECT COUNT(*) AS total_clicks FROM ad_clicks"
    elif "impression" in q:
        sql = "SELECT SUM(impressions) AS total_impressions FROM ad_impressions"
    elif "gmv" in q or "revenue" in q:
        sql = "SELECT ROUND(SUM(items_value_inr), 2) AS total_gmv_inr FROM orders WHERE LOWER(status) = 'delivered'"
    elif "city" in q:
        sql = """
            SELECT city, COUNT(*) AS delivered_orders, ROUND(SUM(items_value_inr), 2) AS gmv_inr
            FROM orders WHERE LOWER(status) = 'delivered'
            GROUP BY city ORDER BY delivered_orders DESC LIMIT 5
        """
    elif "objective" in q or "campaign" in q:
        sql = """
            SELECT c.objective, COUNT(DISTINCT c.campaign_id) AS campaigns, ROUND(SUM(cl.cost_inr), 2) AS spend_inr
            FROM campaigns c LEFT JOIN ad_clicks cl ON c.campaign_id = cl.campaign_id
            GROUP BY 1 ORDER BY spend_inr DESC
        """
    else:
        return {
            "answer": "Please clarify your question with specific metrics or dimensions (e.g., total delivered orders, total ad spend, total clicks, GMV by city, or spend by campaign objective).",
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

    records = df.to_dict(orient="records")
    return {
        "answer": f"Here are the results: {records}",
        "value": None,
        "sql": sql.strip(),
    }