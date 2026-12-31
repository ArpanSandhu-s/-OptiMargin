-- Run in pgAdmin after loading the dataset. Currency: see dataset_metadata.
SELECT * FROM optimargin.dataset_metadata;
-- Executive overview: profit is source-reported/synthetic, not return-adjusted.
SELECT ROUND(SUM(sales),2) AS revenue,ROUND(SUM(profit),2) AS profit,
 ROUND(100*SUM(profit)/NULLIF(SUM(sales),0),2) AS profit_margin_pct,
 COUNT(DISTINCT order_id) AS orders,
 ROUND(SUM(sales)/NULLIF(COUNT(DISTINCT order_id),0),2) AS average_order_value
FROM optimargin.v_sales_detail;
-- Monthly target performance; no line-level target multiplication.
SELECT * FROM optimargin.v_monthly_region ORDER BY month_start,region;
-- Loss-making products.
SELECT product_id, product_name, category,
       ROUND(SUM(sales), 2) AS revenue,
       ROUND(SUM(profit), 2) AS profit
FROM optimargin.v_sales_detail
GROUP BY product_id, product_name, category
HAVING SUM(profit) < 0
ORDER BY profit ASC;

-- Order-level operational measures (not weighted by number of product lines).
SELECT region,COUNT(*) AS orders,COUNT(*) FILTER(WHERE returned) AS returned_orders,
 ROUND(100.0*COUNT(*) FILTER(WHERE returned)/NULLIF(COUNT(*),0),2) AS return_rate_pct,
 ROUND(AVG(ship_date-order_date),2) AS avg_days_to_ship
FROM optimargin.v_order_detail GROUP BY region ORDER BY region;
-- Example top customers with window function.
WITH totals AS (
 SELECT customer_id,customer_name,SUM(sales) AS revenue,COUNT(DISTINCT order_id) AS orders
 FROM optimargin.v_sales_detail GROUP BY 1,2
)
SELECT *,DENSE_RANK() OVER(ORDER BY revenue DESC) AS revenue_rank FROM totals ORDER BY revenue_rank LIMIT 20;
-- Discount buckets: association, not causal effect.
SELECT CASE WHEN discount=0 THEN '0%' WHEN discount<=0.10 THEN '1-10%'
 WHEN discount<=0.20 THEN '10-20%' ELSE '20%+' END AS discount_band,
 COUNT(*) AS lines, SUM(sales) AS sales,SUM(profit) AS profit,
 ROUND(100*SUM(profit)/NULLIF(SUM(sales),0),2) AS margin_pct
FROM optimargin.v_sales_detail GROUP BY 1 ORDER BY 1;
