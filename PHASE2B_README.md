# OptiMargin Phase 2B | Windows runbook

**No Alteryx installation required for these steps.** This is an extension ZIP,
not a replacement for Phase 1. Extract the contents of the archive into the
existing OptiMargin root (the folder containing requirements.txt, .env,
scripts/model.py and database/schema.sql). The archive contains only new paths;
it does not include .env, Phase 1 CSVs, schema.sql, or any license information.
If a same-named Phase 2B file already exists, back it up and compare before
overwriting. Do not discard your existing project.

## Architecture and safety
- Original verified schema `optimargin`: read-only in every new script.
- `optimargin_lab`: independently seeded copy of original star-like schema,
  with append-only promotion. No automatic reset, truncate, or replacement.
- `om_staging`: raw JSONB, exactly one accepted/rejected decision per record,
  validated records view.
- `om_etl`: run audit, quarantine view, per-field validation errors, rule
  metrics, reconciliation, monitoring views.
- Distinct schema names intentionally avoid collisions with the earlier
  proposed staging/etl SQL. Do not run that earlier migration for this package.
- Full audits (clean and corrupted snapshot) never write the lab. Only
  explicit --mode incremental promotes to lab. Any error blocks promotion
  for the entire incremental batch, although audit/quarantine data is retained.
- Batch hash is SHA-256 over all four source files, including metadata. Same
  bytes + mode + engine return the existing terminal audit result, not a
  second promotion. A changed hash with previously committed natural keys
  is rejected. Existing dimension/order identities must agree.
- PostgreSQL transaction and advisory lock serialize cooperating runs.
  In a forced or unexpected promotion failure, all staged and promoted rows
  roll back; a separate FAILED audit entry is recorded. Failed batches can
  be retried. Malformed files (e.g. missing columns) fail before registration.
  Failed runs have zero committed staged counts. Do not infer rows processed
  from a failed status.

## 0. Confirm you are at the correct project root in VS Code
Open PowerShell:
```powershell
Get-Location
Test-Path .env
Test-Path scripts/model.py
Test-Path data/generated/demo/orders.csv
.\.venv\Scripts\python.exe -m scripts.verify
```
Stop if Phase 1 does not pass. No new dependencies beyond Phase 1
(psycopg, openpyxl and xlrd). Keep .env private. Use the existing app DB owner.

## 1. Run the new reference tests
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.fixtures
.\.venv\Scripts\python.exe -m scripts.phase2.verify_fixtures
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
Fixture generation writes only data/phase2/; it never rewrites data/generated/demo/.
The standard unittest command should report 16 tests, with the PostgreSQL
lifecycle test skipped unless explicitly given a disposable database DSN.
15 are offline tests (7 Phase 1, 8 Phase 2B). See docs/PHASE2B_TEST_REPORT.md
and test log for actual executed results.

## 2. Apply migration and seed lab
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.pipeline init
```
This reads and checks every original Phase 1 row against local canonical CSVs,
runs database/migrations/002_etl_infrastructure.sql, initializes the lab
using the original Phase 1 DDL with only the schema name changed, and seeds
all baseline rows. It is safe to re-run: existing lab is preserved and its
baseline subset verified. Do not run Phase 1 load --replace during Phase 2.
If you get a permissions error, check the application role owns this database.

## 3. Audit clean + corrupted + missing-target fixtures
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.pipeline run data/phase2/clean_baseline
.\.venv\Scripts\python.exe -m scripts.phase2.pipeline run data/phase2/corrupted_batch
.\.venv\Scripts\python.exe -m scripts.phase2.pipeline run data/phase2/missing_target
.\.venv\Scripts\python.exe -m scripts.phase2.reconcile
```
Expected counts:
- Clean: 9951 input/accepted, 0 rejected.
- Corrupted: 9968 input, 9951 accepted, 17 rejected, 18 errors.
- Missing target: 1 input, 0 accepted, 1 rejected, 1 error.
COMPLETED for audit means the validation/reporting ran successfully, not that
every record passed. Rule failures may exceed rejected records because one
record can fail multiple checks. Counts span all three CSV types.

Original and lab remain identical at this point. In pgAdmin Query Tool,
open database/phase2_monitoring.sql and run queries individually.

## 4. Promote only an incremental lab batch
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.pipeline run data/phase2/incremental_batch --mode incremental
.\.venv\Scripts\python.exe -m scripts.phase2.pipeline run data/phase2/incremental_batch --mode incremental
.\.venv\Scripts\python.exe -m scripts.phase2.reconcile
```
First time: 13 accepted records (12 sales lines / distinct new orders, 1 return).
Second identical run: IDEMPOTENT REPLAY, same batch UUID. Lab:
9588 sales lines, 4812 orders, 280 returns, 96 targets,
USD 5,656,939.35 revenue and USD 1,073,305.37 profit.
Original Phase 1 remains 9576 / 4800 / 279, USD 5,655,739.35 revenue,
USD 1,073,090.37 profit. The lab contains fictional added transactions.

## 5. Deliberate rollback (lab only)
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.pipeline run data/phase2/rollback_batch --mode incremental --fail-after-sales
```
Expected nonzero exit and INTENTIONAL ROLLBACK after fact_sales. This is
a deliberate fault-injection test, not a setup error. The load has already
attempted inserts, but the transaction rolls back. A FAILED run is recorded.
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.reconcile
.\.venv\Scripts\python.exe -m scripts.verify
```
Lab must remain exactly at 9588 lines; Phase 1 must pass. Do not rerun the
rollback fixture without the failure flag unless you intentionally want to
test successful retry (which adds another 12 lab sales lines).
The integration suite independently tests this successful retry.

## 6. Prepare files for Alteryx, even without Designer
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.contract data/phase2/corrupted_batch alteryx/phase2_handoff
```
Inputs, Python reference answers and blank native-output directory are
created. Build Designer workflows against input/ only (not reference/).
See alteryx/contracts/ALTERYX_CONTRACT.md for the tool map and exact output
fields. Once Designer is available, implement and save your .yxmd and
write native results into native_output. No .yxmd is included because native
format/execution has not been verified.

Then compare (only AFTER actual native execution):
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.contract data/phase2/corrupted_batch alteryx/phase2_handoff/native_output --compare
.\.venv\Scripts\python.exe -m scripts.phase2.pipeline run data/phase2/corrupted_batch --alteryx-output alteryx/phase2_handoff/native_output
```
Pipeline compares before logging; engine label reports equivalent external
output, not proof of execution. Keep native workflow, screenshots and run
log as actual evidence. Do NOT copy reference outputs to native_output and
claim Alteryx ran.

## 7. Optional isolated PostgreSQL automated lifecycle test
**Never run on your main project database.** Create a separate empty database
named optimargin_phase2_test owned by optimargin_app in pgAdmin (execute CREATE
DATABASE separately). The test refuses existing OptiMargin schemas and does
not drop its test schemas. On Windows, if your role password contains special
characters, use libpq connection keyword quoting in the DSN, or set a separate
test-role password. Avoid committing credentials; clear temporary env var.

```powershell
$env:OM_PHASE2_TEST_DSN = "host=localhost port=5432 dbname=optimargin_phase2_test user=optimargin_app password=YOUR_PASSWORD"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_phase2_postgres.py' -v
Remove-Item Env:OM_PHASE2_TEST_DSN
```
One integration test runs an entire lifecycle in a blank test database: Phase 1,
twice init, clean and corrupted audits, missing target, incremental insert,
identical replay, different bytes with same keys, forced mid-promotion failure,
original/lab row equality after rollback, retry, reconciliation. Use a fresh
test database for subsequent test runs. It intentionally leaves evidence
for inspection; it never drops schemas.

## Phase 2B gate
Send screenshots or terminal text of fixture verification, clean/corrupted
batch results, first incremental and replay, intentional rollback followed by
reconciliation, and Phase 1 verification. Do not send .env or credentials.
Alteryx native validation, Designer license activation and Windows-side tests
remain pending. No Phase 3 work is included.

## Suggested gitignore additions (optional; existing .gitignore unchanged)
```
data/phase2/
alteryx/phase2_handoff/
```
Fixtures are reproducible and explicitly synthetic. Retain manifests,
reference scripts, docs and your own .yxmd in Git as appropriate.
