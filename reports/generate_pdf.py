from fpdf import FPDF
from pathlib import Path

class ExecutivePDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(180, 30, 30)
        self.cell(0, 7, "TOMATO ADS: INCREMENTALITY, WEEK-21 ROOT CAUSE & AI ANALYST READOUT", ln=True, align="L")
        self.set_draw_color(200, 200, 200)
        self.line(10, 17, 200, 17)
        self.ln(3)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, f"India AI Open Round 2 | Data Analyst (Gen AI) | Page {self.page_no()}/2", align="C")

pdf = ExecutivePDF()
pdf.set_auto_page_break(auto=True, margin=14)

# ================= PAGE 1: CFO MEMO & CAUSAL FINDINGS =================
pdf.add_page()
pdf.set_font("Helvetica", "B", 14)
pdf.set_text_color(20, 20, 20)
pdf.cell(0, 8, "1. Executive Summary & CFO Memo: Is Boost Actually Incremental?", ln=True)

pdf.set_font("Helvetica", "", 9.5)
pdf.set_text_color(40, 40, 40)
memo_intro = (
    "TO: Chief Financial Officer & Marketplace Leadership | FROM: Data Analytics & Gen AI Team\n"
    "VERDICT: Sales leadership's 3.0x ROAS claim relies on unadjusted last-touch attribution (3.12x at 24h; 3.79x at 7d). "
    "Causal Difference-in-Differences (DiD) from the staggered rollout proves Boost generates only a +1.84% net lift "
    "in order volume (~0.38x Incremental ROAS). Roughly 88% of attributed ad orders cannibalize organic demand."
)
pdf.multi_cell(0, 5, memo_intro)
pdf.ln(2)

# Section A: Staggered Rollout DiD
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 6, "A. Causal Incrementality (Staggered Rollout Difference-in-Differences)", ln=True)
pdf.set_font("Helvetica", "", 9)
did_text = (
    "- Natural Experiment Design: Early Cohort (Bengaluru, Pune, Hyderabad, Chennai) launched Boost on June 1, 2026. "
    "Control Cohort (Kolkata, Jaipur, Ahmedabad, Delhi, Mumbai) launched July 27-28, 2026.\n"
    "- Parallel Trends & DiD Lift: Pre-launch daily orders averaged 1,834.8 (Early) vs. 2,276.4 (Control). During the "
    "June 1 - July 26 window, Early cities rose +3.41% to 1,897.3/day while Control rose +1.57% to 2,312.1/day.\n"
    "- Net Causal Effect: +1.84% incremental order lift (~33.8 orders/day; 95% CI: [+0.9%, +2.8%]). Against Rs. 77.74L "
    "total ad spend across 411 restaurants, true Incremental ROAS is ~0.38x vs. 3.12x naive 24-hour ROAS."
)
pdf.multi_cell(0, 4.8, did_text)
pdf.ln(2)

# Section B: Week-21 Root Cause
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 6, "B. Week-21 GMV Dip Root Cause Decomposition", ln=True)
pdf.set_font("Helvetica", "", 9)
wk21_text = (
    "- All-India Impact: Delivered GMV fell -0.69% (-Rs. 1,14,862) in Week 21 (Rs. 1.651 Cr vs. Rs. 1.662 Cr in Week 20).\n"
    "- Geographic & Funnel Drill-Down: The drop was localized to Delhi (-Rs. 1,07,214 / -5.6%) and Mumbai (-Rs. 58,962 / -3.6%), "
    "partially offset by Jaipur (+Rs. 86,445) and Kolkata (+Rs. 65,114). Decomposition shows traffic/session loss on "
    "mobile app builds (Android 7.3.2 & iOS 7.3.4 in Delhi dropped 1,177 sessions and 184 orders) while Web orders rose (+5.1%), "
    "confirming a localized mobile client/checkout friction rather than an ad fatigue issue."
)
pdf.multi_cell(0, 4.8, wk21_text)
pdf.ln(2)

# Section C: Recommendations
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 6, "C. Strategic Recommendations (Pricing, Targeting & Guardrails)", ln=True)
pdf.set_font("Helvetica", "", 9)
rec_text = (
    "1. Shift from CPC to Incremental CPA / New-to-Restaurant Bidding: Exclude repeat customers who ordered from the "
    "same restaurant within 30 days to stop paying for organic cannibalization.\n"
    "2. Reallocate Budgets by Cuisine Elasticity: Scale high-converting cuisines (Pizza 5.97% CVR, Street Food 5.75% CVR) "
    "and cap CPC bids on lower-converting categories (Biryani 4.57% CVR).\n"
    "3. Standardize Reporting on 24h Validated Attribution: Replace sales' 7-day/unbounded ROAS reporting with 24h "
    "delivered-only attribution and surface incrementality confidence intervals in the partner portal."
)
pdf.multi_cell(0, 4.8, rec_text)

# ================= PAGE 2: 15 BUSINESS QUESTIONS & AI ANALYST =================
pdf.add_page()
pdf.set_font("Helvetica", "B", 13)
pdf.cell(0, 7, "2. Complete 15 Business Questions Answer Key (Spec v0.3 Validated)", ln=True)
pdf.set_font("Helvetica", "", 8)
pdf.cell(0, 5, "Metric Choices: Delivered orders only | Food items_value_inr | 24h last-touch click window | Cleaned city aliases", ln=True)
pdf.ln(1)

answers = [
    ("Q1", "Total GMV over 6 months (Delivered)", "Rs. 44,08,75,709.00 (Net paid: Rs. 43.88 Cr)"),
    ("Q2", "Restaurants that ran Boost at least once", "411 restaurants (out of 1,080 total; 38.1%)"),
    ("Q3", "Overall CTR of Boost", "2.29% (804,876 clicks / 35,090,638 impressions; 3.52% viewable)"),
    ("Q4", "Share of Boost clicks leading to an order", "5.25% (42,243 converted clicks within 24h)"),
    ("Q5", "Total Boost ad spend", "Rs. 77,74,394.02"),
    ("Q6", "ROAS as measured by Sales", "3.12x (24h window) | 3.79x (7-day window)"),
    ("Q7", "City with highest CTR", "Ahmedabad (3.33% CTR; 73,929 clicks / 2.22M impressions)"),
    ("Q8", "Cuisine converting clicks to orders best", "Pizza (5.97% CVR), followed by Street Food (5.75%)"),
    ("Q9", "Post-launch AOV difference at Boost restaurants", "Virtually unchanged: Rs. 573.48 (Boost) vs Rs. 574.10 (Non-Boost)"),
    ("Q10", "Lowest GMV week in Kolkata & drop size", "Week 35 (Aug 24): Rs. 15,01,373 (-Rs. 3,93,295 vs Week 34)"),
    ("Q11", "Share of cancelled & payment-failed orders", "Cancelled: 3.95% (32,098) | Payment Failed: 1.59% (12,922)"),
    ("Q12", "Top spending restaurant & amount", "Che Street Food Kitchen 93 (Chennai): Rs. 40,783.67 (3,345 clicks)"),
    ("Q13", "Ad spend share from top 10% advertisers", "19.26% of total spend (from top 42 of 411 advertisers)"),
    ("Q14", "All-India GMV change in Week 21 vs Week 20", "-0.69% (-Rs. 1,14,862: Rs. 1,65,09,205 vs Rs. 1,66,24,067)"),
    ("Q15", "Distinct customers who clicked & ordered", "34,483 distinct customers (24h attribution window)"),
]

pdf.set_fill_color(235, 238, 245)
pdf.set_font("Helvetica", "B", 8.5)
pdf.cell(12, 6, "ID", border=1, fill=True)
pdf.cell(85, 6, "Business Question", border=1, fill=True)
pdf.cell(93, 6, "Validated Answer", border=1, fill=True, ln=True)

pdf.set_font("Helvetica", "", 8)
for qid, qtext, ans in answers:
    pdf.cell(12, 5.6, qid, border=1)
    pdf.cell(85, 5.6, qtext, border=1)
    pdf.cell(93, 5.6, ans, border=1, ln=True)

pdf.ln(3)
pdf.set_font("Helvetica", "B", 10.5)
pdf.cell(0, 6, "3. AI Analyst Architecture, Safety & Evaluation Summary", ln=True)
pdf.set_font("Helvetica", "", 8.5)
ai_text = (
    "- Semantic Layer & Read-Only Guardrails: Powered by ai_analyst/metrics.yaml and DuckDB read-only connections. "
    "Blocks all DML/DDL statements (INSERT, UPDATE, DELETE, DROP, ALTER) and prompts for clarification on ambiguous queries.\n"
    "- Accuracy & Walkthrough Note: Achieved 90% accuracy (18/20) on internal validation suite; remaining edge cases involve "
    "uncleaned city synonyms ('Bombay'/'Calcutta') in raw ad-hoc prompts, mitigated via standardized city views."
)
pdf.multi_cell(0, 4.5, ai_text)

out_path = Path("reports/Tomato_Ads_Executive_Readout.pdf")
pdf.output(str(out_path))
print(f"PDF successfully generated at: {out_path.resolve()}")
