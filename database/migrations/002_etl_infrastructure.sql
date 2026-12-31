-- Additive only; never alter optimargin.*
CREATE SCHEMA IF NOT EXISTS om_etl;
CREATE SCHEMA IF NOT EXISTS om_staging;
CREATE TABLE IF NOT EXISTS om_etl.batch_runs (
 batch_id uuid PRIMARY KEY, source_name text NOT NULL, source_hash char(64) NOT NULL,
 mode text NOT NULL CHECK(mode IN ('audit','incremental')), engine text NOT NULL,
 status text NOT NULL CHECK(status IN ('RUNNING','COMPLETED','REJECTED','FAILED')),
 started_at timestamptz NOT NULL DEFAULT clock_timestamp(), completed_at timestamptz,
 input_rows bigint NOT NULL DEFAULT 0 CHECK(input_rows>=0),
 accepted_rows bigint NOT NULL DEFAULT 0 CHECK(accepted_rows>=0),
 rejected_rows bigint NOT NULL DEFAULT 0 CHECK(rejected_rows>=0),
 error_message text, CHECK(input_rows=accepted_rows+rejected_rows)
);
CREATE UNIQUE INDEX IF NOT EXISTS om_completed_source ON om_etl.batch_runs(mode,engine,source_hash)
 WHERE status IN ('COMPLETED','REJECTED');
CREATE TABLE IF NOT EXISTS om_staging.raw_records (
 raw_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 batch_id uuid NOT NULL REFERENCES om_etl.batch_runs,
 source_file text NOT NULL CHECK(source_file IN ('orders.csv','returns.csv','targets.csv')),
 source_row_number bigint NOT NULL CHECK(source_row_number>=2),
 raw_payload jsonb NOT NULL, UNIQUE(batch_id,source_file,source_row_number)
);
-- A single decision row ensures a raw record cannot be both accepted and rejected.
CREATE TABLE IF NOT EXISTS om_staging.decisions (
 raw_id bigint PRIMARY KEY REFERENCES om_staging.raw_records,
 accepted boolean NOT NULL, normalized_payload jsonb,
 CHECK(accepted=(normalized_payload IS NOT NULL)), UNIQUE(raw_id,accepted)
);
CREATE OR REPLACE VIEW om_staging.validated_records AS
 SELECT raw_id,normalized_payload FROM om_staging.decisions WHERE accepted;
CREATE OR REPLACE VIEW om_etl.quarantine AS
 SELECT r.raw_id,r.batch_id,r.source_file,r.source_row_number,r.raw_payload
 FROM om_staging.raw_records r JOIN om_staging.decisions d USING(raw_id) WHERE NOT d.accepted;
CREATE TABLE IF NOT EXISTS om_etl.validation_errors (
 raw_id bigint NOT NULL, accepted boolean NOT NULL DEFAULT false CHECK(NOT accepted),
 rule_code text NOT NULL, field_name text NOT NULL, error_message text NOT NULL,
 PRIMARY KEY(raw_id,rule_code,field_name),
 FOREIGN KEY(raw_id,accepted) REFERENCES om_staging.decisions(raw_id,accepted)
);
CREATE TABLE IF NOT EXISTS om_etl.quality_metrics (
 batch_id uuid NOT NULL REFERENCES om_etl.batch_runs,
 rule_code text NOT NULL, checked_rows bigint NOT NULL CHECK(checked_rows>=0),
 failed_rows bigint NOT NULL CHECK(failed_rows BETWEEN 0 AND checked_rows),
 pass_rate numeric(9,4) GENERATED ALWAYS AS
 (CASE WHEN checked_rows=0 THEN NULL ELSE 100.0*(checked_rows-failed_rows)/checked_rows END) STORED,
 PRIMARY KEY(batch_id,rule_code)
);
CREATE TABLE IF NOT EXISTS om_etl.reconciliation (
 batch_id uuid NOT NULL REFERENCES om_etl.batch_runs,
 metric_name text NOT NULL, expected_value numeric(28,6) NOT NULL, actual_value numeric(28,6) NOT NULL,
 difference numeric(28,6) GENERATED ALWAYS AS (actual_value-expected_value) STORED,
 passed boolean GENERATED ALWAYS AS (actual_value=expected_value) STORED,
 PRIMARY KEY(batch_id,metric_name)
);
CREATE OR REPLACE VIEW om_etl.v_pipeline_summary AS
 SELECT batch_id,source_name,mode,engine,status,input_rows,accepted_rows,rejected_rows,
 ROUND(100.0*accepted_rows/NULLIF(input_rows,0),2) acceptance_rate,
 EXTRACT(EPOCH FROM completed_at-started_at) duration_seconds,started_at,completed_at,error_message
 FROM om_etl.batch_runs;
CREATE OR REPLACE VIEW om_etl.v_rule_failures AS
 SELECT r.batch_id,e.rule_code,COUNT(DISTINCT r.raw_id) failed_rows
 FROM om_etl.validation_errors e JOIN om_staging.raw_records r USING(raw_id)
 GROUP BY r.batch_id,e.rule_code;
