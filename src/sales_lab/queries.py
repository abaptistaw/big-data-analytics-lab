"""Fixed, bounded result sets. Integer monetary arithmetic; no floating sums."""
import hashlib
import json

QUERIES = {
    "kpis": """SELECT COUNT(*) AS lines, SUM(quantity) AS units,
        SUM(gross_cents) AS gross_cents, SUM(revenue_cents) AS revenue_cents,
        SUM(cost_cents) AS cost_cents, SUM(profit_cents) AS profit_cents,
        SUM(CASE WHEN profit_cents < 0 THEN 1 ELSE 0 END) AS negative_sales
        FROM sales_data""",
    "monthly": """SELECT SUBSTR(CAST(sale_date AS VARCHAR),1,7) AS month,
        COUNT(*) AS lines, SUM(revenue_cents) AS revenue_cents, SUM(profit_cents) AS profit_cents
        FROM sales_data GROUP BY 1 ORDER BY 1""",
    "category_channel": """SELECT category, channel, COUNT(*) AS lines,
        SUM(revenue_cents) AS revenue_cents, SUM(profit_cents) AS profit_cents
        FROM sales_data GROUP BY 1,2 ORDER BY 1,2""",
    "company_month": """SELECT category, COUNT(*) AS lines,
        SUM(revenue_cents) AS revenue_cents, SUM(profit_cents) AS profit_cents
        FROM sales_data WHERE company_id=42 AND sale_date>='2025-07-01' AND sale_date<'2025-08-01'
        GROUP BY 1 ORDER BY 1""",
    "top_companies": """SELECT company_id, COUNT(*) AS lines,
        SUM(revenue_cents) AS revenue_cents, SUM(profit_cents) AS profit_cents
        FROM sales_data GROUP BY 1 ORDER BY profit_cents DESC, company_id LIMIT 10""",
}
QUERY_LABELS = {
    "kpis":("Global indicators","Indicadores globales"),
    "monthly":("Monthly sales","Ventas mensuales"),
    "category_channel":("Category and channel","Categoría y canal"),
    "company_month":("Company 42 · July","Empresa 42 · julio"),
    "top_companies":("Top 10 companies by profit","10 empresas por utilidad")
}
FORMATS=("csv","parquet","duckdb")

def canonical_digest(rows):
    """Deterministic across storage formats for int/string/None results."""
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(",",":"),default=str).encode("utf-8")).hexdigest()

def round_order(formats,query_index,round_index):
    """Rotate leading format so one format is not always measured first."""
    shift=(query_index+round_index)%len(formats)
    return formats[shift:]+formats[:shift]
