-- Read-only. Connect to your existing optimargin database.
SELECT * FROM om_etl.v_pipeline_summary ORDER BY started_at DESC;
SELECT * FROM om_etl.v_rule_failures ORDER BY batch_id,rule_code;
SELECT q.batch_id,q.source_file,q.source_row_number,q.raw_payload,e.rule_code,e.field_name,e.error_message
FROM om_etl.quarantine q JOIN om_etl.validation_errors e USING(raw_id)
ORDER BY q.batch_id,q.source_file,q.source_row_number,e.rule_code,e.field_name;
SELECT * FROM om_etl.reconciliation WHERE NOT passed;
SELECT * FROM om_etl.quality_metrics ORDER BY batch_id,rule_code;
SELECT 'baseline' AS warehouse,COUNT(*) AS lines,COUNT(DISTINCT order_id) AS orders,
 SUM(sales) AS revenue,SUM(profit) AS profit,COUNT(DISTINCT order_id) FILTER(WHERE returned) AS returns
 FROM optimargin.v_sales_detail
UNION ALL
SELECT 'lab',COUNT(*),COUNT(DISTINCT order_id),SUM(sales),SUM(profit),COUNT(DISTINCT order_id) FILTER(WHERE returned)
 FROM optimargin_lab.v_sales_detail;
