# Final verification and evidence

Recorded from the project owner's reported results and screenshots through 2026-12-31. Not a claim that the final local repository or all six UI pages were independently inspected.

## Evidence already supplied

| Component | Observed or reported result |
|---|---|
| Phase 1 | Baseline: 9,576 sales lines; 4,800 orders; revenue $5,655,739.35; profit $1,073,090.37 |
| Phase 2 | Native Alteryx parity PASS; batch COMPLETED and idempotent replay |
| Phase 3 | Nine analytics views executed and spot-checked with no bad floats |
| Phase 4 | Three Tableau dashboards visible, KPI values match |
| Phase 5 | Excel Pivot Analysis with chart and four slicers visible; totals match |
| Phase 6 | Health, overall KPIs, Central KPIs, monthly response and Swagger visible |
| Phase 7 | Live Executive Overview, database connected, matching KPI cards and monthly breakdown |

Phase 3 counts (reported): executive 1; monthly 24; regional 4; product 60; customer 600; discount 4; target variance 96; data quality 6; rule failures 33. The last two are historical view row counts, not the count of rejected records for a single batch.

Audit batch: be9f505b-3e75-4390-b117-47a53463b007. 9,968 input, 9,951 accepted, 17 rejected, 18 errors, 16 distinct rule codes, 99.83% accepted.

## Final local checks — mark after performing

- [ ] Run warehouse verification (read-only).
- [ ] Run Alteryx native comparator with the actual generated outputs (not reference copies).
- [ ] Run the opt-in Phase 6 tests: expected 15/15 pass.
- [ ] Run frontend tests: expected 6/6; production build succeeds.
- [ ] Run phase8_smoke.py against the running local API.
- [ ] Executive: apply Central filter; revenue $1,438,171.25; reset returns baseline; date/category/segment filters work.
- [ ] Profitability: 4 discount bands, 10 lowest-profit products (not necessarily loss-making), pagination/export.
- [ ] Targets: 96 month-region rows, actual $5,655,739.35, target $4,765,580, variance $890,159.35.
- [ ] Customers: 600 full-scope customers, filter, pagination/export.
- [ ] Data quality: select the specific corrupted batch; verify all counts above.
- [ ] What-if: 10% relative reduction, incremental profit approximately $84,829.07, projected margin 20.17%; test 0% returns unchanged values.
- [ ] Test actual Tableau filter scope and Excel slicers; compare totals again after reset.
- [ ] Save final native .yxmd, .twb/.twbx, and .xlsx in project root subfolders. Test reopening each.
- [ ] Collect non-sensitive screenshots and test output.
- [ ] Inspect Git staging for secrets and private data; commit and optionally push.

## Definitions and caveats

The validation pass compares accepted records and rule/field identities; it does not independently prove every future input works. The audit accepted count spans orders, returns and targets. Baseline and lab are separate. API calculations are read-only and targets have their own filter grain. Tableau/Excel snapshots need a new export to reflect new data. Local frontend build does not equal public deployment.

No live tests have been run by the Phase 8 handoff generator against the owner's Windows machine; run these checks before calling the full project verified.
