# OptiMargin — Phase 7: React analytics dashboard

This is an additive extension for your existing OptiMargin project. It contains
only the frontend source, dependency lock, client-side tests and this guide.
There are no migrations, no data reloads, no new credentials, and no changes to
your Phase 6 API. The frontend does **not** contain a hardcoded KPI dataset.

## Installation (Windows PowerShell)

1. Extract the ZIP to a temporary directory. Copy the *contents* of the extracted
   OptiMargin folder into your existing project root
   `E:\OptiMargin_Phase1\OptiMargin`. Merge the frontend directory.
   Do not delete any existing work, .env, Tableau or Excel files.
2. Start PostgreSQL as usual. Keep the existing FastAPI terminal running, or
   launch it from the project root:

   ```powershell
   cd E:\OptiMargin_Phase1\OptiMargin
   .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```

3. Open a **second** terminal. You'll need Node.js 22 or newer and npm.
   Check:

   ```powershell
   node -v
   npm -v
   ```

   If Node is not found, install the Node.js LTS release from its official
   website, restart VS Code, and repeat the checks.

4. Install the locked dependencies, run tests, and start Vite:

   ```powershell
   cd E:\OptiMargin_Phase1\OptiMargin\frontend
   npm ci
   npm test
   npm run dev
   ```

   Expected: 6 tests pass. Vite reports http://127.0.0.1:5173/.
   Paste that address into your browser manually. Keep both terminals open.
   If PowerShell blocks npm.ps1, run the same commands as npm.cmd ci,
   npm.cmd test and npm.cmd run dev. No execution-policy change is necessary.

5. If FastAPI runs on another port, create frontend/.env.local from
   frontend/.env.example and change OM_API_URL, then restart Vite.
   The same-origin Vite proxy forwards /api and /health to the local backend.
   Port 5173 is strict; if occupied, stop the other development server.

## Verify the actual dashboard

- Overview: revenue $5,655,739.35, profit $1,073,090.37, margin 18.97%, orders
  4,800, AOV $1,178.28, return rate 5.81%. Refresh.
- Set Region = Central, click Apply filters; revenue should be $1,438,171.25.
  Reset. Try date, category and segment filters.
- Profitability: discount-band margins, 10 lowest-profit products
  (they may be profitable overall), product page navigation, CSV export.
- Target performance: choose first-to-last months and region; target comparisons
  intentionally do not inherit category/segment or partial-day filters. Across
  all matched targets, actual $5,655,739.35, target $4,765,580, variance $890,159.35.
- Customer analytics: revenue-ranked top customers and paginated table. Apply
  segment filter; use Next/Previous and CSV export.
- Data quality: select the corrupted batch with ID
  be9f505b-3e75-4390-b117-47a53463b007. Verify 9,968 processed, 9,951 accepted,
  17 quarantined, 18 violations, 99.83% acceptance. The default is most recent
  batch, not necessarily this batch. Sales filters deliberately do not apply.
- What-if simulator: reset sales filters, choose 10%, run simulation. Expected
  incremental profit $84,829.07, projected margin 20.17%, under fixed demand,
  volume and cost assumptions. The slider applies only after clicking Run
  simulation; changing sales filters re-runs with the last applied reduction.
- Stop FastAPI briefly and press Refresh: a recoverable error appears. Restart
  FastAPI and press Retry. No changes to warehouse records.
- Resize your window for mobile view, open the navigation menu.

## Production build (local demo)

```powershell
npm run build
npm run preview
```

Paste http://127.0.0.1:4173/ into the browser. Keep FastAPI running. This is a
local preview, not a public production deployment. The compiled frontend has
relative API paths; any real hosting needs a reverse proxy forwarding /api and
/health to FastAPI plus authentication and a secure deployment setup.
The API is read-only but not authenticated; do not expose it publicly as-is.

## Project conventions

- React, Vite, Tailwind CSS, Recharts, Lucide icons; no external API or CDN
  needed at runtime. All figures load through FastAPI.
- Business date filters are inclusive and applied only after pressing Apply.
  Target filters are independent and use month-start dates (no repeated targets).
- KPI percentages are percentage points received from the API, never multiplied
  by 100 again. Revenue and profit are source-reported, not net of returns.
- Undefined ratios display an em dash. No records and server errors have
  explicit states. Request cancellation prevents stale filter responses.
- Product and customer tables use server pagination. CSV exports only the
  visible page/response and escapes formula-like fields. Ingestion history and
  rule detail request up to 1,000 records; this exceeds the current fixture size.
- The discount simulator is an accounting sensitivity model, not a forecast.
- Dependency versions are locked. Recharts 2 is used for compatibility with
  React 18; npm may show a deprecation warning for its older major branch.

## Verification report

The frontend unit tests (6) cover clean query construction, target grain,
matched target aggregation, safe CSV, POST requests and API errors. Vite
production build was executed. Browser interactions were tested against
intercepted mock API responses, using totals derived from the canonical
synthetic baseline. The mock responses were used only for verification and are
not shipped or used by the application. The actual local PostgreSQL integration
requires your above live smoke checks; the frontend has no access to your
laptop's database in this workspace.
