# Alteryx Designer file integration contract (Phase 2C pending)

Goal: implement the reference business rules natively in Designer and compare
its actual outputs to the independently implemented Python reference. The
Python pipeline does not invoke Designer. A reference-output parity test
only proves the comparator works. No native .yxmd has been created or tested.

## Folder export
Run from project root:
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.contract data/phase2/corrupted_batch alteryx/phase2_handoff
```
input/orders.csv, input/returns.csv and input/targets.csv have the exact Phase
1 field headers prefixed by source_row_number. This is the 1-based logical
CSV record position counting header as row 1 (not physical multiline line).
Keep the id attached to every record. metadata.json provides source and
target_source. Treat raw values as strings (e.g. malformed quantity) until
rules have inspected them. Preserve UTF-8, headers, comma delimiter and
proper CSV quoting.

## Native output
In native_output/, create all four CSVs including header-only empty outputs.
No extra columns, same order.
- accepted_orders.csv: source_row_number followed by original LINE_FIELDS
  (see input/orders.csv). Trim every string, normalize quantity as int, sales
  and profit to USD cents, discount to 6 decimal places, dates ISO yyyy-mm-dd.
- accepted_returns.csv: source_row_number,order_id
- accepted_targets.csv: source_row_number,month_start,region,revenue_target,source
- validation_errors.csv:
  source_file,source_row_number,rule_code,field_name,error_message
  One row per rule/field failure, with source_file exactly orders.csv,
  returns.csv or targets.csv. No duplicates. Any rejected input has at least
  one error; accepted rows never have error rows. The comparison checks
  identity, normalized accepted values, and exact (file,row,rule,field)
  signatures. Human-readable error wording may differ. Python audit persists
  its corresponding reference rule text.

## Recommended Designer implementation sequence
1. Input Data for each file; Select all raw fields to V_WString with adequate
   lengths, retain source_row_number as integer. Do not use Auto Field before
   preserving invalid values.
2. Formula / Data Cleansing for trim; don't replace missing strings with
   zeros. Build row-level rule flags after guarded date/number conversion.
   Negative sales invalid; negative profit valid. Use Decimal-compatible
   values and fixed precision. Preserve input row ID for sorting.
3. Targets: first evaluate required fields, date first-of-month, region,
   positive money and source. Validate first valid unique (month_start,
   region), compare with existing target context for incremental. Use Sort,
   Unique/Join or multi-row logic; invalid first row must not claim a key.
4. Orders: derive order month and Join validated target keys (or context).
   Check required fields, quantity, discount, dates, numeric validity.
   Compare customer/product attributes and order headers to first valid
   row with the same key; reject inconsistent records. Duplicated sales line
   keys must be rejected against first valid accepted record. Use stable
   source row order; do not let an invalid earlier row reserve the key.
   An iterative macro or carefully ordered group processing may be required
   for general first-valid semantics when different checks interact.
5. Returns: Join to distinct accepted order IDs (+ context for incremental);
   reject orphan or repeated order IDs.
6. For each rule/field emit a row with source identity and error code;
   Union those errors. Deduplicate only exact rule/field duplicates.
   Use Join with rejected identity list to split accepted/rejected. Output
   Data for accepted per-file CSVs and error CSV. Browse/Summarize counts.
7. Save .yxmd under alteryx/workflows; preserve relative paths or set user
   constants. Run clean, corrupted, missing-target fixtures and compare,
   then separately test incremental context. Do not publish mock results.

## Validation semantics
See docs/DATA_QUALITY_RULES.md. Reference processes targets then orders then
returns; within each file in source_row_number order. First valid key wins.
All applicable independent field failures are recorded (not simply first
error). Failed rows do not claim identity. Targets may refer to regions
represented by incoming order raw values or existing lab geography; promotion
also requires the merged Phase 1 contract to pass. No deletion or update.

## Incremental lookup context
For a fresh unpromoted fixture:
```powershell
.\.venv\Scripts\python.exe -m scripts.phase2.contract data/phase2/incremental_batch alteryx/incremental_handoff --mode incremental
```
context/ contains committed lab sales, returns and targets as lookup-only
CSV files (without source_row_number), NOT additional incoming records.
Use those keys/attributes for duplicate/consistency checks. If the sample
incremental fixture already committed, choose a new distinct fixture or
fresh test database; same keys will correctly reject. Context snapshot may
be stale if another batch runs, so the pipeline recomputes under the lab lock.
After native execution compare with --mode incremental and optionally load
using pipeline run ... --mode incremental --alteryx-output <native folder>.
Audit and incremental use distinct modes; identical terminal hash+engine
replays existing results. The same sales-line IDs in a differently hashed
or differently labeled batch cannot promote again.
