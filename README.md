# OptiMargin | Retail Intelligence & Profitability Analytics

An end-to-end retail intelligence and profitability analytics platform that transforms synthetic retail transactions into validated warehouse data, financial insights, interactive BI reports and a cloud-hosted full-stack web application.

**Live dashboard:** [optimargin.onrender.com](https://optimargin.onrender.com/) | [API documentation](https://optimargin.onrender.com/docs) | [API health check](https://optimargin.onrender.com/health)

## Live deployment

The React dashboard and FastAPI service run together in a multi-stage Docker container hosted on Render. The backend connects to a migrated Neon PostgreSQL database using a dedicated read-only role. The live demo does not depend on the developer's laptop.

> This is a public portfolio demonstration using synthetic data. Free-tier hosting may spin down during inactivity, so the first request can take longer. No uptime guarantee is implied.

[View the dashboard screenshots](#application-screenshots) · [Explore the project architecture](#architecture) · [Run locally](#run-locally-windows-powershell)

**Dataset:** fictional retail data, January 2024–December 2025, generated with seed 42. All financial amounts are USD. This is a synthetic-data portfolio demonstration, not a production enterprise service or real company analysis.

**Validation:** 35/35 local automated checks passed, the Vite production and cloud Docker builds succeeded, and all six deployed dashboard pages were manually verified.

## Results

| Metric | Reconciled baseline |
|---|---:|
| Sales lines | 9,576 |
| Distinct orders | 4,800 |
| Customers / products | 600 / 60 |
| Units sold | 28,968 |
| Revenue | $5,655,739.35 |
| Profit | $1,073,090.37 |
| Profit margin | 18.97% |
| Average order value | $1,178.28 |
| Returned orders | 279 |
| Return rate | 5.81% |

### Architecture

```mermaid
flowchart TD
  A[Synthetic orders, returns, targets] --> B[Python reference validation]
  A --> C[Alteryx native validation]
  B --> D[Parity check]
  C --> D
  D --> E[PostgreSQL ETL audit and quarantine]
  A --> F[Verified baseline warehouse]
  E --> G[Audit and rule-failure views]
  F --> H[SQL analytics views and detailed facts]
  H --> I[CSV exports]
  G --> I
  I --> J[Tableau dashboards]
  I --> K[Excel financial analysis]
  H --> L[FastAPI]
  G --> L
  L --> M[React analytics dashboard]
  E --> N[Isolated incremental lab warehouse]
```

The Phase 2 audit pipeline preserves the original Phase 1 warehouse; explicit incremental promotion affects the separate lab schema. The API uses detailed warehouse views for dynamic filters, with reconciliation against the Phase 3 KPI view. Tableau and Excel are snapshot-based deliverables; the web application queries the FastAPI service dynamically.

### Cloud deployment architecture

```mermaid
flowchart LR
  U[Visitors] -->|HTTPS| R
  subgraph Render[Render Docker web service]
    R[React dashboard] -->|Same-origin API requests| A[FastAPI]
  end
  A -->|TLS / read-only role| N[(Neon PostgreSQL)]
  G[GitHub main branch] -->|Docker build and deployment| Render
  P[Verified local PostgreSQL] -->|Selected-schema backup and restore| N
```

The cloud migration includes the main warehouse, Phase 3 analytics views, active ETL audit and staging schemas, and incremental lab schema. The earlier legacy ETL/staging schemas are excluded. Database credentials are provided through the server-side `OPTIMARGIN_DSN` environment variable and are not committed to GitHub.

## Features

- PostgreSQL warehouse, SQL analytics, source-to-warehouse reconciliation.
- Native Alteryx validation with Python-reference parity, quarantine, rule-level errors and idempotent replay.
- Three Tableau dashboards: Executive Overview, Profitability Explorer, Data Quality Monitor.
- Excel workbook with financial reporting, target analysis, discount sensitivity, pivot chart and slicers.
- Read-only FastAPI service: filtered analytics, targets, data quality, pagination, Swagger and what-if calculations.
- React application: executive, profitability, targets, customers, quality and discount simulator pages.
- Cloud deployment: Docker multi-stage build, Render HTTPS hosting, Neon PostgreSQL and least-privilege database access.

## Data quality demonstration

The corrupted-batch audit reported 9,968 input records, 9,951 accepted, 17 quarantined and 18 rule violations (99.83% acceptance). The accepted rows consist of 9,576 sales lines, 279 returns and 96 targets. The native Alteryx accepted rows and rule/field identities matched the Python reference. Replaying the identical batch returned the same completed run. One rejected record may have multiple violations.

## Findings from the synthetic demonstration

- Technology generated about $690,964 profit, approximately 64.4% of overall profit.
- Central had the highest regional revenue, $1,438,171.25.
- Observed profit margin fell from 32.5% at zero discount to -18.4% in the above-20% discount band. This is descriptive association, not proof of causality.
- A hypothetical 10% relative reduction in current discounts adds about $84,829 in modeled profit, assuming fixed demand, unit volume and cost. It is not a demand forecast.
- The matched monthly regional revenue target totals $4,765,580; actual revenue exceeds it by $890,159.35.

## Run locally (Windows PowerShell)

From the project root (the directory containing requirements.txt):

1. For first-time setup on a dedicated empty database, follow the preserved Phase 1 guide (docs/phase1_readme.md after final handoff) and PHASE2B_README.md. Never replace an existing database just to run the demo. Apply the saved Phase 3 migration to the intended database after Phase 2 setup. For Alteryx, follow its contract and run the native workflow against exported input files; use the Python reference path if Designer is unavailable, but do not claim native parity without running Designer.
2. Configure a private .env using .env.example. Install requirements with the chosen Python virtual environment, then:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

3. In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

4. Manually open http://127.0.0.1:5173/ for the dashboard and http://127.0.0.1:8000/docs for API documentation. See PHASE6_README.md and PHASE7_README.md.

## Project structure

| Directory | Purpose |
|---|---|
| database/ | Schema, migrations and analytical queries |
| scripts/ | Data generation, validation, load and reconciliation |
| tests/ | Contract, ETL and backend tests |
| alteryx/ | Native workflow, contract and handoff |
| tableau/ | Tableau workbook and synthetic exports |
| excel/ | Financial analysis workbook |
| backend/ | FastAPI application |
| frontend/ | React and Vite application |
| docs/ | Definitions, tests and portfolio evidence |
| Dockerfile | Multi-stage frontend build and Python runtime |
| .dockerignore | Excludes local credentials and unwanted build files |
| backend/web.py | Serves React assets and existing FastAPI routes in one service |

## Verification and limitations

The final test run on the local Windows environment reported:

| Verification suite | Result |
|---|---:|
| End-to-end API smoke checks | 14 / 14 passed |
| Backend tests (including live PostgreSQL checks) | 15 / 15 passed |
| Frontend unit tests | 6 / 6 passed |
| **Total final automated checks** | **35 / 35 passed** |
| Vite production build | Successful |

Native Alteryx parity and idempotent ETL replay were also verified. The final test totals refer to these three suites; some checks overlap in coverage. See [the final verification checklist](docs/final_verification.md) for additional manual checks, and [the reported terminal results](docs/screenshots/final_test_results.txt) for the final run.

Re-run the final test suites with the existing database and local API running:

```powershell
.\.venv\Scripts\python.exe scripts\phase8_smoke.py
$env:OM_API_LIVE = "1"
.\.venv\Scripts\python.exe -m unittest discover -s tests\phase6 -v
Remove-Item Env:OM_API_LIVE
cd frontend
npm.cmd test
npm.cmd run build
```

The live smoke checks target the demonstrated synthetic fixture and audit batch. If recreating the database, use the corresponding newly generated batch ID where supported; the Phase 6 live test fixture also references the original batch UUID. Native workflow file paths may need adjustment on a different machine.

### Cloud verification

| Deployment check | Result |
|---|---|
| Neon schema and warehouse migration | Passed |
| Reconciled executive KPIs | Matched baseline |
| Docker build and web service startup | Passed |
| Executive overview, profitability, targets, customers, data quality and simulator pages | Manually verified |
| Central region filter | Matched the local baseline |
| Target achievement | 118.68% |
| Data-quality audit | 9,968 processed; 17 quarantined; 18 violations |
| 10% relative discount reduction scenario | $84,829.07 modeled incremental profit |

To repeat the existing 14 API smoke checks against the public HTTPS deployment from Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -c "import sys; from scripts.phase8_smoke import run; sys.exit(run(sys.argv[1], sys.argv[2]))" "https://optimargin.onrender.com" "be9f505b-3e75-4390-b117-47a53463b007"
```

The 35/35 automated result above refers to the local final test run; cloud page checks are separate. The cloud smoke command is provided for repeatable verification.

### Limitations and security

- Revenue and profit are source-reported, not adjusted for refunds; an order can appear in more than one filtered category.
- Margins are weighted by revenue. Targets are available only at month-region grain.
- The discount simulator assumes unchanged demand, volume and cost; it is not a predictive model.
- The public API is a read-only demonstration with no user authentication; it is intended for synthetic data only, not proprietary or personal information.
- The cloud backend uses a restricted database role and TLS. Never publish credentials, database dumps or private environment files.
- Free-tier compute and database quotas can affect response times and availability.

## Application screenshots

Actual screenshots captured during local development and verification. All retail records shown are synthetic. The interactive web application is now also available at the live deployment link above.

### Executive overview

Executive KPIs and business performance from the local FastAPI and PostgreSQL service.

![Executive overview](docs/screenshots/React%20executive%20dashboard.png)

### Profitability analysis

Explore product profitability and profit margins across discount bands.

![Profitability analysis](docs/screenshots/Profitability%20analysis.png)

### Target performance

Actual revenue of $5,655,739.35 versus a target of $4,765,580, yielding 118.68% achievement.

![Target performance](docs/screenshots/Revenue%20vs%20target.png)

### Customer analytics

Top customers by revenue, with segment filters and customer-level records.

![Customer analytics](docs/screenshots/Customer%20dashboard.png)

### Data quality monitoring

Corrupted-batch audit: 17 quarantined records, 18 rule violations and 99.83% acceptance.

![Data quality monitoring](docs/screenshots/Validation%20monitoring.png)

### What-if discount simulator

A 10% relative discount reduction produces $84,829.07 modeled incremental profit, assuming unchanged demand, volume and cost.

![What-if discount simulator](docs/screenshots/Discount%20simulator.png)

### Native Alteryx validation workflow

Data preparation, validation, consistency checks and accepted-record outputs.

![Native Alteryx validation workflow](docs/screenshots/Native%20validation%20workflow.png)

### Tableau executive dashboard

Business KPIs, category profit, regional revenue and monthly trends.

![Tableau executive dashboard](docs/screenshots/Tableau%20executive%20dashboard.png)

### Excel financial analysis

Regional sales and profit PivotTable and PivotChart with slicers.

![Excel financial analysis](docs/screenshots/Excel%20pivot%20analysis.png)

### FastAPI Swagger documentation

OpenAPI documentation for the local analytics service.

![FastAPI Swagger documentation](docs/screenshots/FastAPI%20documentation.png)

### Final passing tests

14 API smoke checks, 15 backend tests and 6 frontend tests passed; the Vite production build succeeded.

![Final passing tests](docs/screenshots/Final%20passing%20tests.png)
