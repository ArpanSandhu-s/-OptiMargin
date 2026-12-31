# Business requirements and data contract

## Business objective
Make retail profitability and operating performance visible to management.
Stakeholders are Finance (margin and targets), Sales (regional/product
performance), Operations (returns and dispatch), and Data Analysts (quality).

## Phase 1 acceptance criteria
1. Validate schema, primary/foreign keys, valid discounts and quantities,
   consistent order/product/customer metadata and known returns.
2. Load a full snapshot atomically. Reject accidental duplicate loading;
   explicit replacement must not inflate results.
3. Distinguish an order line from an order and a month-region target.
4. Reconcile every database row with canonical normalized input, including
   data origin. Reconcile analytical-view totals to the source after joins.
5. Produce executable SQL for executive KPIs, monthly targets, product losses,
   return rate, dispatch duration, top customers and discount bands.
6. All checks pass on the user's local environment before Phase 2.

## Grain / data dictionary
| Table | Grain | Primary key | Details |
|---|---|---|---|
| dim_customer | One customer | customer_id | Name, segment |
| dim_product | One catalogue item | product_id | Source product ID, name, category, subcategory |
| dim_location | One country-region-state-city combination | location_id | Deterministic hash of geography |
| dim_date | One calendar day | date_id | Year, quarter, month, month_start |
| fact_orders | One order | order_id | Customer/location, order date, dispatch date, mode |
| fact_sales | One sale line | sales_line_id | Order/product keys, sales, profit, quantity, discount |
| fact_returns | One returned order | order_id | Presence = flagged as returned; no amount or date |
| fact_targets | One month and region | month_start, region | Hypothetical revenue targets |
| dataset_metadata | One active snapshot | singleton | Currency, source, target provenance and load time |

The fact_orders header avoids repeating inconsistent order-level information.
v_sales_detail presents a denormalized analytical line-grain interface.
v_order_detail supports order-level analytics, v_monthly_region joins
aggregated actuals to targets at identical granularity. This is a
star-like analytical model with a normalized order header.

## Canonical fields
orders.csv contains the sales_line_id, order_id, order_date, ship_date,
ship_mode, customer_id, customer_name, segment, product_id,
source_product_id, product_name, category, subcategory, country, region,
state, city, quantity, sales, profit, discount. Dates ISO yyyy-mm-dd;
money USD with cents; discount fractional [0,1]; integer quantity > 0.
returns.csv contains unique order_id values of orders flagged returned.
targets.csv contains month_start, region, revenue_target, source;
first calendar day of month. metadata.json describes source and currency.

## KPI definitions and caveats
- Revenue = SUM(sales) for lines; sales are already discounted, do not apply
  discount again. Not net revenue after refunds.
- Profit = SUM(profit) as reported by source or generated for demo.
  It is not independently audited net income.
- Profit margin = SUM(profit)/SUM(sales) times 100. Never average line margins.
- AOV = SUM(sales)/COUNT(DISTINCT order_id).
- Return rate = returned orders / distinct orders. Do not count returned lines.
- Average days to ship = mean(ship_date - order_date) across unique orders;
  not delivery delay or on-time delivery because no promised date is available.
- Target achievement = revenue / monthly regional target; compare at
  month-region grain, not by joining targets to every sale line.
- Negative profit indicates loss-making line or aggregated product.
- Discount vs margin is descriptive association, not proof of causality.
- Revenue leakage, RFM, forecast, financial scenarios, Alteryx and dashboard
  are Phase 2+ features. Do not claim them as completed.

## Scope choices
Snapshot replacement only, with explicit guard; no incremental loads or
deployed service yet. Dedicated local app DB role. All generated demo data
and targets fictional. Tableau Sample Superstore also represents a fictitious
company and can be imported separately. No external API in this phase.
