# OptiMargin | Phase 1
A retail business intelligence and decision-support platform in development.
Phase 1 delivers the data contract, source adapter, PostgreSQL foundation,
quality checks and SQL analysis. React, FastAPI, Alteryx, Tableau and Excel
workflows are intentionally reserved for subsequent phases.

## 1. Software (Windows)
- Python 3.11 or 3.12 (this project was tested on 3.12).
- VS Code, Python extension.
- PostgreSQL 16 or 17 with pgAdmin 4: https://www.postgresql.org/download/windows/
- Git optional. No Alteryx, Tableau license, Node, or Docker needed yet.

Extract the ZIP into any folder (e.g. G:\OptiMargin). In VS Code choose
File > Open Folder, and select the actual OptiMargin folder containing
requirements.txt. Open a PowerShell terminal.

## 2. Python environment
Run one command at a time from the project root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If `py -3.12` is unavailable try `py -3.11` or `python` after checking
the installed version. Select .venv\Scripts\python.exe as the VS Code
interpreter (Ctrl+Shift+P, Python: Select Interpreter).
No activation is required; this avoids PowerShell execution policy issues.

## 3. PostgreSQL
Install PostgreSQL locally; use default port 5432 if free. The installer asks
for a password for the administrative postgres account. Keep it private.
Skip optional Stack Builder. Open pgAdmin -> Servers -> local PostgreSQL;
connect as postgres. Right-click the default postgres database -> Query Tool.

Run these **separately**, using your own local password in the first statement:
```sql
CREATE ROLE optimargin_app WITH LOGIN PASSWORD 'YOUR_OWN_LOCAL_PASSWORD';
```
Then clear the editor, and run:
```sql
CREATE DATABASE optimargin OWNER optimargin_app;
```

If you already created them, do not recreate or delete anything. Use a
dedicated empty database, then open the project .env in VS Code. Set
DB_PASSWORD to your optimargin_app password (no surrounding quotes).
If necessary, change DB_PORT. Never commit .env or share the password.

## 4. Dataset and schema
Default synthetic demo: 4,800 fictional orders in 2024–2025, generated
with seed 42. It includes multi-line orders, product costs represented via
synthetic profit, returns, locations, discounts and hypothetical targets.
It is not real customer data and no actual business findings are claimed.

```powershell
.\.venv\Scripts\python.exe -m scripts.generate_demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.init_db
.\.venv\Scripts\python.exe -m scripts.load_warehouse
.\.venv\Scripts\python.exe -m scripts.verify
```

Run one command at a time; continue only after the prior command succeeds.
Read the final verification output and compare to the reference below.
The data is generated in data/generated/demo/ and the normal loader refuses
to overwrite any existing snapshot. On an intentional repeat of the
same demo database, use `-m scripts.load_warehouse --replace` then
`-m scripts.verify`. This **replaces all OptiMargin warehouse rows**,
so only do it when you explicitly want to replace the snapshot.

## 5. Expected result, default demo seed 42
- 9,576 sales lines
- 4,800 distinct orders
- 600 customers, 60 products, 8 locations, 736 calendar days
- 279 returned orders (5.8125% return rate)
- 96 monthly regional target rows
- Revenue: USD 5,655,739.35
- Profit: USD 1,073,090.37 (source/synthetic profit; not adjusted for returns)
- Final message: PHASE 1 PASSED: complete source-to-warehouse and KPI reconciliation.

Open pgAdmin and refresh Databases. Select optimargin > Query Tool and run
database/analytics_queries.sql (copy each query or select one at a time).
SELECT * FROM optimargin.v_sales_detail LIMIT 10; is another simple check.

## 6. Optional alternate dataset: Tableau US Sample Superstore
Official source: https://public.tableau.com/app/learn/sample-data
The Superstore Sales sample represents a fictitious business. Choose the
US Sample Superstore .xlsx or .xls with Orders and Returns worksheets.
If Tableau Desktop is installed, the file can also be found under the
My Tableau Repository/Datasources folder. Workbook editions may differ.
Copy it to data/raw and rename it to superstore.xlsx (or superstore.xls
if it is an older Excel format; don't just change the file extension).

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_superstore "data/raw/superstore.xlsx"
```

The adapter uses source sales and source profit rounded to cents; no
currency conversions. Targets are generated separately and labeled
synthetic_plan, not Tableau-supplied values. It does not infer actual refunds,
unit cost, payment receipt, or delivery dates. Sample records are never
bundled or passed off as real company data. Standard US workbook variants
are supported; if a different edition raises a validation error, report it
rather than suppressing the check. The .xlsx reader was tested on a small
representative fixture, not a downloaded actual Superstore workbook.
The .xls adapter has not been integration-tested.

To switch to the converted dataset **after** the demo passes:
```powershell
.\.venv\Scripts\python.exe -m scripts.load_warehouse --data data/generated/superstore --replace
.\.venv\Scripts\python.exe -m scripts.verify --data data/generated/superstore
```
This replaces the existing demo snapshot. The expected totals will differ
from the default demo; verification compares against the imported source.
Final portfolio should clearly identify the dataset used.

## 7. Troubleshooting
- Connection refused: start PostgreSQL Windows service using Services;
  verify .env host/port.
- Password authentication failed: check the dedicated app role password,
  not the postgres admin password; verify DB_USER.
- database does not exist: create optimargin as described above.
- No module named scripts: run the command from the project root.
- No module named psycopg/openpyxl/xlrd: use the virtual environment interpreter
  and install requirements.
- Duplicate snapshot: expected safety guard; only use --replace intentionally.
- Dataset mismatch: do not proceed. Keep the failing output for debugging.
- Do not upload your .env, DB password, or private data to GitHub.

## 8. Phase gate
Run the seven tests, init, loader and verifier on your own Windows system.
Save a screenshot of the terminal after PHASE 1 PASSED and of pgAdmin's
executive KPI query. Run the optional source adapter if you want that
dataset, then verify the alternate snapshot too.
Do not proceed to Phase 2 before the gate passes locally.
The included docs contain business requirements, grain definitions, KPI
semantics, and a test record for the temporary PostgreSQL integration run.
