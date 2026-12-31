CREATE SCHEMA IF NOT EXISTS optimargin;
CREATE TABLE IF NOT EXISTS optimargin.dim_customer (
 customer_id text PRIMARY KEY, customer_name text NOT NULL, segment text NOT NULL
);
CREATE TABLE IF NOT EXISTS optimargin.dim_product (
 product_id text PRIMARY KEY, source_product_id text NOT NULL, product_name text NOT NULL,
 category text NOT NULL, subcategory text NOT NULL
);
CREATE TABLE IF NOT EXISTS optimargin.dim_location (
 location_id text PRIMARY KEY, country text NOT NULL, region text NOT NULL,
 state text NOT NULL, city text NOT NULL, UNIQUE(country,region,state,city)
);
CREATE TABLE IF NOT EXISTS optimargin.dim_date (
 date_id date PRIMARY KEY, year integer NOT NULL, quarter integer NOT NULL CHECK(quarter BETWEEN 1 AND 4),
 month integer NOT NULL CHECK(month BETWEEN 1 AND 12), month_start date NOT NULL
);
-- One row per order. This is the authoritative order-level grain.
CREATE TABLE IF NOT EXISTS optimargin.fact_orders (
 order_id text PRIMARY KEY, customer_id text NOT NULL REFERENCES optimargin.dim_customer,
 location_id text NOT NULL REFERENCES optimargin.dim_location,
 order_date date NOT NULL REFERENCES optimargin.dim_date,
 ship_date date NOT NULL REFERENCES optimargin.dim_date, ship_mode text NOT NULL,
 CHECK(ship_date >= order_date)
);
-- One row per line; dimensions are accessible through the order header and product.
CREATE TABLE IF NOT EXISTS optimargin.fact_sales (
 sales_line_id text PRIMARY KEY, order_id text NOT NULL REFERENCES optimargin.fact_orders,
 product_id text NOT NULL REFERENCES optimargin.dim_product, quantity integer NOT NULL CHECK(quantity > 0),
 sales numeric(18,2) NOT NULL CHECK(sales >= 0), profit numeric(18,2) NOT NULL,
 discount numeric(9,6) NOT NULL CHECK(discount BETWEEN 0 AND 1)
);
CREATE TABLE IF NOT EXISTS optimargin.fact_returns (
 order_id text PRIMARY KEY REFERENCES optimargin.fact_orders
);
CREATE TABLE IF NOT EXISTS optimargin.fact_targets (
 month_start date NOT NULL CHECK(EXTRACT(DAY FROM month_start)=1),
 region text NOT NULL, revenue_target numeric(18,2) NOT NULL CHECK(revenue_target > 0),
 source text NOT NULL, PRIMARY KEY(month_start,region)
);
CREATE TABLE IF NOT EXISTS optimargin.dataset_metadata (
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 source text NOT NULL, target_source text NOT NULL, currency char(3) NOT NULL,
 loaded_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_orders_date ON optimargin.fact_orders(order_date);
CREATE INDEX IF NOT EXISTS ix_orders_customer ON optimargin.fact_orders(customer_id);
CREATE INDEX IF NOT EXISTS ix_orders_location ON optimargin.fact_orders(location_id);
CREATE INDEX IF NOT EXISTS ix_sales_order ON optimargin.fact_sales(order_id);
CREATE INDEX IF NOT EXISTS ix_sales_product ON optimargin.fact_sales(product_id);
CREATE OR REPLACE VIEW optimargin.v_sales_detail AS
SELECT s.sales_line_id, o.order_id, o.order_date, o.ship_date, o.ship_mode,
 c.customer_id,c.customer_name,c.segment,p.product_id,p.source_product_id,p.product_name,p.category,p.subcategory,
 l.location_id,l.country,l.region,l.state,l.city,s.quantity,s.sales,s.profit,s.discount,
 (r.order_id IS NOT NULL) AS returned
FROM optimargin.fact_sales s
JOIN optimargin.fact_orders o USING(order_id)
JOIN optimargin.dim_customer c ON o.customer_id=c.customer_id
JOIN optimargin.dim_product p ON s.product_id=p.product_id
JOIN optimargin.dim_location l ON o.location_id=l.location_id
LEFT JOIN optimargin.fact_returns r USING(order_id);
CREATE OR REPLACE VIEW optimargin.v_order_detail AS
SELECT o.*, l.region, l.country, (r.order_id IS NOT NULL) AS returned
FROM optimargin.fact_orders o
JOIN optimargin.dim_location l USING(location_id)
LEFT JOIN optimargin.fact_returns r USING(order_id);
CREATE OR REPLACE VIEW optimargin.v_monthly_region AS
WITH actual AS (
 SELECT date_trunc('month',order_date)::date AS month_start,region,
 SUM(sales) AS revenue,SUM(profit) AS profit, COUNT(DISTINCT order_id) AS order_count
 FROM optimargin.v_sales_detail GROUP BY 1,2
)
SELECT COALESCE(a.month_start,t.month_start) AS month_start,
 COALESCE(a.region,t.region) AS region, COALESCE(a.revenue,0) AS revenue,
 COALESCE(a.profit,0) AS profit, COALESCE(a.order_count,0) AS order_count,
 t.revenue_target,t.source AS target_source,
 ROUND(100*COALESCE(a.revenue,0)/NULLIF(t.revenue_target,0),2) AS target_achievement_pct
FROM actual a FULL JOIN optimargin.fact_targets t USING(month_start,region);
