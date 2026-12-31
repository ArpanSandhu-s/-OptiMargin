"""SQL is parameterized; user input never becomes SQL syntax."""
from decimal import Decimal, ROUND_HALF_UP
from .schemas import Filters, TargetFilters, ScenarioInput

SALES = "optimargin.v_sales_detail"
METRICS = """
COUNT(*) AS sales_lines, COUNT(DISTINCT order_id) AS orders,
COUNT(DISTINCT customer_id) AS customers, COUNT(DISTINCT product_id) AS products,
COALESCE(SUM(quantity),0) AS units_sold, COALESCE(SUM(sales),0) AS revenue,
COALESCE(SUM(profit),0) AS profit,
ROUND(100*SUM(profit)/NULLIF(SUM(sales),0),2) AS profit_margin_pct,
ROUND(SUM(sales)/NULLIF(COUNT(DISTINCT order_id),0),2) AS aov,
COUNT(DISTINCT order_id) FILTER (WHERE returned) AS returned_orders,
ROUND(100.0*COUNT(DISTINCT order_id) FILTER (WHERE returned)/
NULLIF(COUNT(DISTINCT order_id),0),2) AS return_rate_pct
"""
MARGIN = "ROUND(100*SUM(profit)/NULLIF(SUM(sales),0),2)"

def where(filters: Filters):
    pairs = [
        ("order_date >= %s", filters.start_date),
        ("order_date <= %s", filters.end_date),
        ("region = %s", filters.region),
        ("category = %s", filters.category),
        ("segment = %s", filters.segment),
    ]
    active = [(s, v) for s, v in pairs if v is not None]
    return (" WHERE " + " AND ".join(s for s, _ in active) if active else "",
            tuple(v for _, v in active))

def kpis(f):
    w,p = where(f)
    return f"SELECT {METRICS} FROM {SALES}{w}",p

def monthly(f):
    w,p = where(f)
    return f"""SELECT date_trunc('month',order_date)::date AS month_start,
    {METRICS} FROM {SALES}{w} GROUP BY 1 ORDER BY 1""",p

def regions(f):
    w,p = where(f)
    return f"SELECT region,{METRICS} FROM {SALES}{w} GROUP BY 1 ORDER BY 1",p

def products(f, limit, offset):
    w,p = where(f)
    return f"""SELECT product_id, product_name, category, subcategory,
    COUNT(*) AS sales_lines, COUNT(DISTINCT order_id) AS orders, SUM(quantity) AS units_sold,
    SUM(sales) AS revenue, SUM(profit) AS profit, {MARGIN} AS profit_margin_pct
    FROM {SALES}{w} GROUP BY 1,2,3,4 ORDER BY profit ASC, product_id LIMIT %s OFFSET %s""",p+(limit,offset)

def customers(f, limit, offset):
    w,p = where(f)
    return f"""SELECT customer_id,customer_name,segment,COUNT(DISTINCT order_id) AS orders,
    SUM(sales) AS revenue,SUM(profit) AS profit,{MARGIN} AS profit_margin_pct,
    COUNT(DISTINCT order_id) FILTER (WHERE returned) AS returned_orders,
    ROUND(100.0*COUNT(DISTINCT order_id) FILTER (WHERE returned)/
    NULLIF(COUNT(DISTINCT order_id),0),2) AS return_rate_pct
    FROM {SALES}{w} GROUP BY 1,2,3 ORDER BY revenue DESC,customer_id LIMIT %s OFFSET %s""",p+(limit,offset)
def discounts(f):
    w, p = where(f)
    return f"""WITH lines AS (
        SELECT CASE WHEN discount=0 THEN 1 WHEN discount<=0.10 THEN 2
        WHEN discount<=0.20 THEN 3 ELSE 4 END AS band, sales, profit
        FROM {SALES}{w}
    ) SELECT CASE band WHEN 1 THEN '0%%' WHEN 2 THEN '>0-10%%'
    WHEN 3 THEN '>10-20%%' ELSE '>20%%' END AS discount_band,
    COUNT(*) AS sales_lines, SUM(sales) AS revenue, SUM(profit) AS profit,
    {MARGIN} AS profit_margin_pct FROM lines GROUP BY band ORDER BY band""", p

def targets(f: TargetFilters):
    pairs=[("month_start >= %s",f.start_month),("month_start <= %s",f.end_month),("region = %s",f.region)]
    active=[(s,v) for s,v in pairs if v is not None]
    w=" WHERE "+" AND ".join(s for s,_ in active) if active else ""
    return """SELECT month_start,region,revenue,profit,revenue_target,target_source,
      revenue-revenue_target AS variance,
      ROUND(100*(revenue-revenue_target)/NULLIF(revenue_target,0),2) AS variance_pct,
      target_achievement_pct FROM optimargin.v_monthly_region"""+w+" ORDER BY month_start,region",tuple(v for _,v in active)

def data_quality(batch_id,limit,offset):
    w=" WHERE b.batch_id=%s" if batch_id else ""
    return """WITH errors AS (
      SELECT r.batch_id, COUNT(*) AS violations
      FROM om_etl.validation_errors e JOIN om_staging.raw_records r USING(raw_id)
      GROUP BY r.batch_id
    ) SELECT b.batch_id,b.source_name,b.mode,b.engine,b.status,b.input_rows,
      b.accepted_rows,b.rejected_rows,b.acceptance_rate AS acceptance_rate_pct,
      COALESCE(e.violations,0) AS violations,b.duration_seconds,b.started_at,b.completed_at
      FROM om_etl.v_pipeline_summary b LEFT JOIN errors e USING(batch_id)"""+w+"""
      ORDER BY b.started_at DESC,b.batch_id LIMIT %s OFFSET %s""",((batch_id,) if batch_id else ())+(limit,offset)

def rule_failures(batch_id,limit,offset):
    w=" WHERE r.batch_id=%s" if batch_id else ""
    return """SELECT r.batch_id,e.rule_code,e.field_name,COUNT(*) AS violations,
    COUNT(DISTINCT r.raw_id) AS failed_rows FROM om_etl.validation_errors e
    JOIN om_staging.raw_records r USING(raw_id)"""+w+"""
    GROUP BY 1,2,3 ORDER BY r.batch_id,e.rule_code,e.field_name LIMIT %s OFFSET %s""",((batch_id,) if batch_id else ())+(limit,offset)

def scenario(f: ScenarioInput):
    w,p = where(f)
    return f"""SELECT COUNT(*) AS sales_lines,COALESCE(SUM(sales),0) AS base_revenue,
    COALESCE(SUM(profit),0) AS base_profit,
    COUNT(*) FILTER (WHERE discount=1) AS unsupported_lines,
    ROUND(COALESCE(SUM(sales*discount/NULLIF(1-discount,0)),0),8) AS recovery
    FROM {SALES}{w}""",p

def calculate_scenario(row, reduction_pct):
    if row["unsupported_lines"]:
        raise ValueError("List price cannot be inferred for selected lines with 100% discount")
    d=lambda x: Decimal(str(x))
    cents=lambda x:x.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
    revenue, profit=d(row["base_revenue"]),d(row["base_profit"])
    uplift=cents(d(row["recovery"])*d(reduction_pct)/100)
    nr,np=revenue+uplift,profit+uplift
    margin=lambda r,p: cents(100*p/r) if r else None
    return dict(reduction_pct=reduction_pct,sales_lines=row["sales_lines"],
        base_revenue=revenue,base_profit=profit,base_margin_pct=margin(revenue,profit),
        incremental_revenue=uplift,incremental_profit=uplift,projected_revenue=nr,
        projected_profit=np,projected_margin_pct=margin(nr,np),
        assumption="Relative discount reduction; assumes unchanged volume, demand and cost. Not a forecast.")
