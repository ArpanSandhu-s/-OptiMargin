# Phase 2B data-quality contract

The canonical source remains Phase 1's three CSVs and metadata. Stage raw
strings as JSONB (no type coercion before validation). Decimal money uses
Phase 1 cent rounding, discount six decimals; ISO dates and positive integer
quantity. Non-finite and overflowing amounts reject. No actual refund data.
Rules have scope by source file and field; one row may fail multiple rules.
Missing values can also trigger a type or business rule.

| Code | File | Failure / field |
|--|--|--|
| DQ001 | orders | sales_line_id already accepted or committed |
| DQ002 | orders | empty order_id |
| DQ003 | orders | empty customer_id |
| DQ004 | orders | negative sales (profit may be negative) |
| DQ005 | orders | quantity not integer in [1,2147483647] |
| DQ006 | orders | discount > 1 |
| DQ007 | orders | discount < 0 |
| DQ008 | orders | order_date or ship_date not valid YYYY-MM-DD |
| DQ009 | orders | ship_date precedes order_date |
| DQ010 | orders | nonnumeric, nonfinite, or overflowing sales/profit or invalid numeric discount |
| DQ011 | returns | unknown, missing, or duplicate order_id |
| DQ012 | targets | existing month_start + region key |
| DQ013 | orders | order_id has conflicting header (customer, region, address, dates, ship mode) |
| DQ014 | orders | order month + region absent from valid targets or committed context |
| DQ015 | orders | other required field blank |
| DQ016 | orders | customer_id or product_id inconsistent with accepted attributes |
| DQ017 | targets | invalid first-of-month date, region, positive target, or source |

A source file with wrong headers/extra/missing CSV cells is a batch format
failure before row staging; field-level blank strings ARE staged/quarantined.
Target source and USD provenance checked; lab matches Phase 1 metadata.
Reference chooses first valid record, not arbitrary deduplication. All rules'
denominator is source-file family row count, including rows where a dependent
rule cannot be evaluated; it is a family-normalized failure rate, not an
independent test coverage or precision metric. The manifest identifies the
expected row and field, not just total errors. The corrupted fixture appends
17 invalid rows, one of which violates two rules (18 error records); an
additional missing-target fixture tests DQ014. All 17 codes are exercised
across the fixtures, with zero valid baseline rows rejected.

## Reconciliation
- Raw input = accepted + rejected; every rejected identity has errors.
- Exact staged raw/normalized/error payload equality, no unexpected rows.
- Accepted orders revenue/profit/distinct order counts vs staged JSONB.
- Lab promotion: exact full warehouse rows vs canonical merged source,
  monthly region metrics vs source, and baseline subset immutable.
- Original Phase 1 exact source row equality and aggregate golden metrics for
  every successful audit/promotion.
- All business metrics use order or line grain as appropriate.

## Scope / limitations
This is a local prototype, full-context validation and full-row
reconciliation rather than a production-scale streaming/database-native
validator. Batch byte hash provides replay identity; natural keys protect
against rewrapped duplicates. Failed runs retain a failure record but no raw
rows because transaction rolled back; for production, immutable raw
object storage is recommended. Engine label identifies verified external
output, not proof of native execution. Native Designer and Windows-side
verification pending.
