-- OptiMargin Phase 3: additive business intelligence views.
-- Run in the optimargin database as the existing project DB owner.
-- No baseline or staging rows are modified.
BEGIN;
CREATE SCHEMA IF NOT EXISTS optimargin_analytics;

CREATE OR REPLACE VIEW optimargin_analytics.v_executive_kpis AS
SELECT COUNT(*) AS sales_lines, COUNT(DISTINCT order_id) AS orders,
       COUNT(DISTINCT customer_id) AS customers,
       COUNT(DISTINCT product_id) AS products,
       SUM(quantity) AS units_sold, SUM(sales) AS revenue, SUM(profit) AS profit,
       ROUND(100 * SUM(profit) / NULLIF(SUM(sales),0),2) AS profit_margin_pct,
       ROUND(SUM(sales) / NULLIF(COUNT(DISTINCT order_id),0),2) AS average_order_value,
       COUNT(DISTINCT order_id) FILTER (WHERE returned) AS returned_orders,
       ROUND(100.0 * COUNT(DISTINCT order_id) FILTER (WHERE returned)
          / NULLIF(COUNT(DISTINCT order_id),0),2) AS return_rate_pct
FROM optimargin.v_sales_detail;

-- Targets stay at month-region grain, never joined directly to sales lines.
CREATE OR REPLACE VIEW optimargin_analytics.v_target_variance AS
SELECT month_start,region,revenue,profit,order_count,revenue_target,target_source,
       revenue - revenue_target AS revenue_variance,
       target_achievement_pct,
       ROUND(100 * profit / NULLIF(revenue,0),2) AS profit_margin_pct,
       CASE WHEN revenue_target IS NULL THEN 'No target'
            WHEN revenue >= revenue_target THEN 'Met' ELSE 'Below target' END AS target_status
FROM optimargin.v_monthly_region;

CREATE OR REPLACE VIEW optimargin_analytics.v_monthly_performance AS
WITH monthly AS (
    SELECT month_start,SUM(revenue) AS revenue,SUM(profit) AS profit,
           SUM(order_count) AS orders,
           CASE WHEN COUNT(revenue_target)=COUNT(*) THEN SUM(revenue_target) END AS revenue_target
    FROM optimargin_analytics.v_target_variance GROUP BY month_start
), growth AS (
    SELECT *,LAG(revenue) OVER(ORDER BY month_start) AS previous_revenue,
           LAG(month_start) OVER(ORDER BY month_start) AS previous_month
    FROM monthly
)
SELECT month_start,revenue,profit,orders,revenue_target,
       revenue-revenue_target AS revenue_variance,
       ROUND(100*revenue/NULLIF(revenue_target,0),2) AS target_achievement_pct,
       ROUND(100*profit/NULLIF(revenue,0),2) AS profit_margin_pct,
       CASE WHEN previous_month = (month_start - INTERVAL '1 month')::date
            THEN ROUND(100*(revenue-previous_revenue)/NULLIF(previous_revenue,0),2)
       END AS month_over_month_growth_pct
FROM growth;

CREATE OR REPLACE VIEW optimargin_analytics.v_regional_performance AS
WITH sales AS (
    SELECT region,SUM(sales) AS revenue,SUM(profit) AS profit,SUM(quantity) AS units_sold
    FROM optimargin.v_sales_detail GROUP BY region
), orders AS (
    SELECT region,COUNT(*) AS orders,COUNT(*) FILTER(WHERE returned) AS returned_orders,
           ROUND(AVG(ship_date-order_date),2) AS avg_days_to_ship
    FROM optimargin.v_order_detail GROUP BY region
)
SELECT s.region,s.revenue,s.profit,s.units_sold,o.orders,o.returned_orders,o.avg_days_to_ship,
       ROUND(100*s.profit/NULLIF(s.revenue,0),2) AS profit_margin_pct,
       ROUND(100.0*o.returned_orders/NULLIF(o.orders,0),2) AS return_rate_pct
FROM sales s JOIN orders o USING(region);

CREATE OR REPLACE VIEW optimargin_analytics.v_product_profitability AS
WITH totals AS (
    SELECT product_id,product_name,category,subcategory,
           SUM(sales) AS revenue,SUM(profit) AS profit,SUM(quantity) AS units_sold,
           COUNT(DISTINCT order_id) AS orders
    FROM optimargin.v_sales_detail GROUP BY product_id,product_name,category,subcategory
)
SELECT *,ROUND(100*profit/NULLIF(revenue,0),2) AS profit_margin_pct,
       DENSE_RANK() OVER(ORDER BY profit DESC) AS profit_rank,
       CASE WHEN profit<0 THEN 'Loss-making' WHEN profit=0 THEN 'Break-even'
            ELSE 'Profitable' END AS profitability
FROM totals;

CREATE OR REPLACE VIEW optimargin_analytics.v_customer_performance AS
WITH totals AS (
    SELECT customer_id,customer_name,segment,SUM(sales) AS revenue,SUM(profit) AS profit,
           COUNT(DISTINCT order_id) AS orders,
           COUNT(DISTINCT order_id) FILTER(WHERE returned) AS returned_orders,
           MAX(order_date) AS latest_order_date
    FROM optimargin.v_sales_detail GROUP BY customer_id,customer_name,segment
)
SELECT *,ROUND(100*profit/NULLIF(revenue,0),2) AS profit_margin_pct,
       DENSE_RANK() OVER(ORDER BY revenue DESC) AS revenue_rank
FROM totals;

CREATE OR REPLACE VIEW optimargin_analytics.v_discount_performance AS
WITH bands AS (
    SELECT *,CASE WHEN discount=0 THEN 1 WHEN discount<=0.10 THEN 2
                  WHEN discount<=0.20 THEN 3 ELSE 4 END AS band_order
    FROM optimargin.v_sales_detail
)
SELECT band_order,CASE band_order WHEN 1 THEN '0%' WHEN 2 THEN '>0-10%'
                           WHEN 3 THEN '>10-20%' ELSE '>20%' END AS discount_band,
       COUNT(*) AS sales_lines,SUM(sales) AS revenue,SUM(profit) AS profit,
       ROUND(100*SUM(profit)/NULLIF(SUM(sales),0),2) AS profit_margin_pct
FROM bands GROUP BY band_order;

CREATE OR REPLACE VIEW optimargin_analytics.v_data_quality AS
WITH errors AS (
    SELECT r.batch_id,COUNT(*) AS rule_violations
    FROM om_etl.validation_errors e JOIN om_staging.raw_records r USING(raw_id)
    GROUP BY r.batch_id
)
SELECT b.batch_id,b.source_name,b.mode,b.engine,b.status,b.started_at,b.completed_at,
       b.input_rows,b.accepted_rows,b.rejected_rows,b.acceptance_rate,
       COALESCE(e.rule_violations,0) AS rule_violations,b.duration_seconds
FROM om_etl.v_pipeline_summary b LEFT JOIN errors e USING(batch_id);

CREATE OR REPLACE VIEW optimargin_analytics.v_rule_failures AS
SELECT r.batch_id,e.rule_code,e.field_name,COUNT(*) AS violations
FROM om_etl.validation_errors e JOIN om_staging.raw_records r USING(raw_id)
GROUP BY r.batch_id,e.rule_code,e.field_name;

-- Transactional gate for the verified synthetic baseline.
-- Any failed check aborts all changes made by this migration.
DO $$
DECLARE k record; v text; amounts record;
BEGIN
    SELECT * INTO k FROM optimargin_analytics.v_executive_kpis;
    IF ROW(k.sales_lines,k.orders,k.customers,k.products,k.revenue,k.profit,k.returned_orders)
       IS DISTINCT FROM ROW(9576::bigint,4800::bigint,600::bigint,60::bigint,
                            5655739.35::numeric,1073090.37::numeric,279::bigint)
    THEN RAISE EXCEPTION 'Phase 3 baseline KPI mismatch'; END IF;

    FOREACH v IN ARRAY ARRAY['v_monthly_performance','v_regional_performance',
        'v_product_profitability','v_customer_performance','v_discount_performance','v_target_variance']
    LOOP
        EXECUTE format('SELECT SUM(revenue) AS revenue,SUM(profit) AS profit FROM optimargin_analytics.%I',v)
            INTO amounts;
        IF ROW(amounts.revenue,amounts.profit) IS DISTINCT FROM ROW(k.revenue,k.profit)
        THEN RAISE EXCEPTION 'Revenue/profit mismatch in %',v; END IF;
    END LOOP;
    IF (SELECT COUNT(*) FROM optimargin_analytics.v_target_variance) <> 96
       OR (SELECT COUNT(*) FROM optimargin_analytics.v_monthly_performance) <> 24
       OR (SELECT SUM(orders) FROM optimargin_analytics.v_regional_performance) IS DISTINCT FROM k.orders
       OR (SELECT SUM(returned_orders) FROM optimargin_analytics.v_regional_performance) IS DISTINCT FROM k.returned_orders
    THEN RAISE EXCEPTION 'Phase 3 grain/count mismatch'; END IF;
    RAISE NOTICE 'PHASE 3 SQL CHECKS PASSED: baseline and analytical totals reconciled';
END $$;
COMMIT;

SELECT * FROM optimargin_analytics.v_executive_kpis;
