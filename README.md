# OptiMargin | Retail Intelligence & Profitability Analytics

An end-to-end portfolio project that turns synthetic retail transactions into validated warehouse data, financial analytics, interactive BI reports and a local web application.

**Dataset:** fictional retail data, January 2024–December 2025, generated with seed 42. All financial amounts are USD. This is a local demonstration, not a production service or real company analysis.

**Validation:** 35/35 final automated checks passed; Vite production build succeeded. [View application screenshots](#application-screenshots).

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

The Phase 2 audit pipeline preserves the original Phase 1 warehouse; explicit incremental promotion affects the separate lab schema. The API uses detailed warehouse views for dynamic filters, with reconciliation against the Phase 3 KPI view. Tableau and Excel are snapshot-based deliverables; the local web app queries the API.

## Features

- PostgreSQL warehouse, SQL analytics, source-to-warehouse reconciliation.
- Native Alteryx validation with Python-reference parity, quarantine, rule-level errors and idempotent replay.
- Three Tableau dashboards: Executive Overview, Profitability Explorer, Data Quality Monitor.
- Excel workbook with financial reporting, target analysis, discount sensitivity, pivot chart and slicers.
- Read-only FastAPI service: filtered analytics, targets, data quality, pagination, Swagger and what-if calculations.
- React application: executive, profitability, targets, customers, quality and discount simulator pages.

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

Revenue/profit are source-reported, not adjusted for refunds; an order can appear in more than one filtered category. Margins are weighted by revenue. Targets are available only at month-region grain. The web app and API are intended for localhost only, without public authentication or production hosting. Never publish credentials, proprietary data or personal account information.

## Application screenshots

Actual screenshots captured during the local demonstration. All retail records shown are synthetic.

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


## Live Deployment

- [Live Analytics Dashboard](https://optimargin.onrender.com/)
- [Interactive API Documentation](https://optimargin.onrender.com/docs)
- [API Health Check](https://optimargin.onrender.com/health)

The application is deployed using Docker on Render,
with Neon PostgreSQL as its cloud database.

Note: The free hosting instance may experience a
cold start after inactivity.
