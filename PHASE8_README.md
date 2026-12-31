# Phase 8 — Final verification and portfolio handoff

Additive files only. Extract the archive to a temporary directory; copy the contents of OptiMargin into E:\OptiMargin_Phase1\OptiMargin. Do not replace any existing project or credentials. No database writes, migrations or Git commands are executed by this extension.

## 1. Verify

In a third PowerShell terminal, keep FastAPI and Vite running.

```powershell
cd E:\OptiMargin_Phase1\OptiMargin
.\.venv\Scripts\python.exe -m scripts.verify
.\.venv\Scripts\python.exe -m scripts.phase2.contract data/phase2/corrupted_batch ../alteryx/phase2_handoff/native_output --compare
$env:OM_API_LIVE = "1"
.\.venv\Scripts\python.exe -m unittest discover -s tests\phase6 -v
Remove-Item Env:OM_API_LIVE
.\.venv\Scripts\python.exe scripts\phase8_smoke.py
cd frontend
npm.cmd test
npm.cmd run build
cd ..
```

Stop and investigate any unexpected failure. The comparator path is the actual external folder shown in your earlier terminal; adjust if you moved it. The smoke check is read-only (the POST computes a scenario, not a database mutation). It expects the demonstrated audit batch UUID; override with --batch-id only for the same fixture on another database. Check docs/final_verification.md for the remaining manual UI checks.

## 2. Gather artifacts

The project root is the inner OptiMargin directory. Copy only actual final versions of your native Alteryx workflow (02_data_validation.yxmd), any workflow dependencies, the four synthetic native output CSVs, Tableau workbook, Excel workbook, and Phase 3 migration if stored outside that root. Suggested locations: alteryx/workflows/, alteryx/phase2_handoff/native_output/, tableau/, excel/, database/migrations/. Keep Tableau CSVs in tableau/exports/ if that is your export folder. Check links/file paths after copying; reconfigure workflow paths if needed and verify it reopens. Keep a private backup of the original files. No native workbooks are included in this handoff.

## 3. Prepare README and Git

After reviewing README_PORTFOLIO.md, preserve the old README (choose a different backup name if it exists):

```powershell
if (-not (Test-Path docs/phase1_readme.md)) { Copy-Item README.md docs/phase1_readme.md }
Copy-Item README_PORTFOLIO.md README.md
Get-Content phase8_gitignore_additions.txt | Add-Content .gitignore
git --version
git init -b main
git add -n .
```

Only initialize if the project root is not already a Git repository; if it is, inspect git status and keep the existing history. Review the dry run. Never stage .env, virtual environments, node_modules, password-bearing scripts, personal data, licenses or dumps. Existing .gitignore excludes .xlsx; if the final Excel workbook contains only reviewed synthetic data, explicitly add that exact workbook with git add -f "excel/OptiMargin_Financial_Analysis.xlsx" (adjust to actual filename). Do not broadly force-add ignored files. Inspect embedded connections and path metadata in Alteryx, Tableau and Excel. A packaged Tableau workbook can contain data. Keep it private if uncertain.

```powershell
git add .
git diff --cached --name-only
git status
```

Review the staged file list and configuration content. Only then:

```powershell
git commit -m "Build OptiMargin end-to-end retail analytics platform"
```

If Git requests author identity, configure your preferred Git name and email for this repo. Create an empty GitHub repository (private initially is safest); do not create a second README there. Set the remote to the actual URL of your repository, then push:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/OptiMargin.git
git push -u origin main
```

If origin already exists, inspect git remote -v before changing it. No GitHub repository is created by this package.

## 4. Final portfolio

Add your actual Tableau Public URL only if published and reviewed for privacy; the demo dataset is synthetic. The web dashboard can be shown in a short local screen recording without public hosting. Finish by adding a concise README screenshot gallery and the real final test results. Use the resume bullet below only after final verification:

Built an end-to-end retail analytics platform using PostgreSQL, Python, Alteryx, Tableau, Excel, FastAPI and React; reconciled 9,576 sales lines and $5.66M synthetic revenue, validated native ETL parity, and quarantined 17 invalid records across 18 rule violations in a corrupted-data test batch.
