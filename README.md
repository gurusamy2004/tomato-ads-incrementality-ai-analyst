# Tomato Ads: Incrementality Analysis & AI Analyst

End-to-end data analytics platform, causal incrementality study, and read-only text-to-SQL AI analyst built for **India AI Open Round 2 — Data Analyst (Gen AI)**.

## Key Findings
- **Causal Incrementality (DiD):** Using the staggered rollout across 9 cities (4 early cities on June 1 vs. 5 control cities on July 27), Boost ads generated a **+1.84% net order lift** (~**0.38x Incremental ROAS**), showing that ~88% of Sales' claimed **3.12x naive 24h ROAS** cannibalizes organic orders.
- **Week-21 GMV Dip Root Cause:** The **-0.69% (-₹1,14,862)** all-India GMV dip in Week 21 was isolated to **Delhi (-5.6%)** and **Mumbai (-3.6%)**, driven by mobile session drops (Android 7.3.2 & iOS 7.3.4) while Web orders rose (+5.1%).
- **15 Business Questions & CFO Readout:** Full answers and strategic pricing/targeting recommendations are available in `reports/Tomato_Ads_Executive_Readout.pdf`.

## Project Structure
- `models/build_db.py`: Loads raw CSVs into DuckDB (`data/tomato_ads.duckdb`).
- `analysis/`: Scripts for data profiling, 15 business questions, DiD incrementality, and Week-21 root-cause decomposition.
- `ai_analyst/`: Semantic layer (`metrics.yaml`) and read-only SQL engine (`analyst.py`) with write-blocking guardrails.
- `api/main.py`: FastAPI `POST /api/ask` endpoint returning `{"answer", "value", "sql"}`.
- `app.py`: Interactive 4-tab Streamlit dashboard (Ads Team View, Restaurant Partner View, AI Analyst, and Budget Optimiser).
- `tests/test_api.py`: Automated `pytest` suite validating API accuracy and ambiguity handling.

## Quick Start
```bash
pip install -r requirements.txt
python models/build_db.py
uvicorn api.main:app --reload
streamlit run app.py
