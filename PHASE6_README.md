# OptiMargin — Phase 6: FastAPI analytics service

This is an **additive extension** for your existing OptiMargin project. It contains
only new backend files, tests, and this README. It does not modify the warehouse,
run migrations, replace data, modify Tableau/Excel, or change your existing .env.
Git initialization is left deferred.

## 1. Install on Windows

Unzip the extension in a temporary folder. Copy the *contents* of the extracted
`OptiMargin` folder into your existing project root:
`E:\OptiMargin_Phase1\OptiMargin`.

Merge the backend and tests directories. Do not replace or delete your existing
project. Your existing `scripts/db.py` loads .env or OPTIMARGIN_DSN exactly as
before. No new credentials are required. If PostgreSQL is stopped, start your
existing PostgreSQL service. Never share the .env or password; do not overwrite it.

In PowerShell inside the project root:

```powershell
cd E:\OptiMargin_Phase1\OptiMargin
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests\phase6 -v
```

Expected: 10 offline tests pass; 5 live tests skip by default.

## 2. Run the read-only live reconciliation

```powershell
$env:OM_API_LIVE = "1"
.\.venv\Scripts\python.exe -m unittest discover -s tests\phase6 -v
Remove-Item Env:OM_API_LIVE
```

Expected for the exact synthetic baseline and corrupted audit batch you reported:
15 tests pass, no failures. The live checks use your actual database, not mock
data. They compare the baseline against the Phase 3 executive KPI view, verify
all six analytics lists, test filters/pagination, validate the audit batch, and
compare the discount scenario against Excel.

If a test fails, stop and inspect the output. The live tests assume that the
original baseline has not been replaced and that the audit batch is still
present. There is no command here that writes, reloads or truncates data.

## 3. Launch

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Open http://127.0.0.1:8000/docs in your browser.
Open http://127.0.0.1:8000/health to check database connectivity.
Press Ctrl+C to stop. If port 8000 is busy, use --port 8001 and update links.

## 4. Endpoints

All percentages in API responses are percentage points (18.97 = 18.97%); USD
amounts are JSON numbers. Undefined ratios are null, not artificial zeroes.

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Connection and warehouse/ETL view presence; Phase 3 executive view presence |
| GET | /api/v1/filter-options | Region, category, segment, date extent |
| GET | /api/v1/kpis | Executive totals |
| GET | /api/v1/monthly | Month-grain KPIs |
| GET | /api/v1/regions | Region-grain KPIs |
| GET | /api/v1/products | Lowest total profit first |
| GET | /api/v1/customers | Highest revenue first |
| GET | /api/v1/discounts | Four discount buckets |
| GET | /api/v1/targets | Month-region actual, target and variance |
| GET | /api/v1/data-quality | Batch-level records and violation counts |
| GET | /api/v1/rule-failures | Batch/rule/field counts |
| POST | /api/v1/simulate-discount | Relative discount reduction sensitivity |

Normal analytics GET endpoints accept optional `start_date`, `end_date`
(inclusive YYYY-MM-DD), `region`, `category`, `segment`. Product/customer
endpoints additionally accept `limit` (1–1000; default 100) and `offset`.
The target endpoint accepts **only** `start_month`, `end_month` (inclusive;
first day of month) and `region`: no category or segment targets exist.

Audit endpoints accept an optional UUID `batch_id` and limit/offset. Omit batch_id
to browse historical runs. Audit counts are intentionally not summed across
different batches or mixed with business sales filters.

Try these in Swagger or in another PowerShell terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/api/v1/kpis
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/kpis?region=Central"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/products?limit=10"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/targets?start_month=2024-01-01&end_month=2024-12-01"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/data-quality?batch_id=be9f505b-3e75-4390-b117-47a53463b007"
Invoke-RestMethod http://127.0.0.1:8000/api/v1/simulate-discount -Method Post -ContentType "application/json" -Body '{"reduction_pct":10}'
```

Expected KPIs: 9,576 lines; 4,800 orders; 600 customers; 60 products; 28,968
units; revenue 5,655,739.35; profit 1,073,090.37; margin 18.97%; AOV 1,178.28;
279 returned orders; 5.81% return rate.

Expected ten-percent relative reduction: about $84,829.07 additional revenue
and profit, projected margin 20.17%. A 20% discount becomes 18%, **not 10%**.
It assumes unchanged demand, volume and cost. It is not a causal forecast.
If any selected lines have a full 100% discount, simulation returns 422 because
list price cannot be inferred. The API rounds uplift to currency cents once
using half-up rounding; Excel can differ by one cent due to floating point.

## 5. Design and limitations

- Filterable SQL aggregates use original proven Phase 1 detailed warehouse
  views rather than trying to filter already aggregated Phase 3 summaries.
  The local Phase 3 SQL file was not available while building this extension.
  The opt-in live test cross-checks the Phase 3 executive view. No new SQL
  migration is needed.
- Orders/returns are counted distinctly at order grain even when filtering by
  category (an order matching multiple categories can appear in each category).
  AOV for a category represents selected line revenue divided by matching
  distinct orders, not full-basket value. Returns mean flagged orders, not
  refunded revenue.
- `optimargin.v_monthly_region` compares actual and target at identical grain;
  unmatched targets remain null where applicable. Target figures are not
  repeated at line grain.
- Data-quality joins count every validation identity separately from rejected
  rows. Raw rejected payloads and error messages are not served.
- SQL values are bound using psycopg placeholders, responses are typed,
  DB transactions read-only with a statement timeout, and DB errors return a
  sanitized 503. The service does not have auth: it is for localhost portfolio
  demonstration, not public production deployment. Do not expose it on a public
  interface without auth and a dedicated least-privilege database account.
- CORS defaults to local Vite ports only. Set OM_CORS_ORIGINS to comma-separated
  trusted origins if your future local frontend uses a different port.
- The build environment had FastAPI, Pydantic and HTTPX, but lacked a running
  PostgreSQL instance and psycopg. Offline HTTP-contract tests were executed
  with a mocked reader; the actual SQL execution is pending your live checks.
