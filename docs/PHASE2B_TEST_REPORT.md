# OptiMargin Phase 2B — validation record

Tested with Python 3.12.16, psycopg 3.3.11, temporary Linux PostgreSQL 16.2.
Actual final full suite: **16 tests passed (7 Phase 1 + 8 Phase 2B offline +
1 PostgreSQL lifecycle)**, 13.327 seconds on this test environment.
This duration is not a production performance claim. Full console record
is PHASE2B_TEST_LOG.txt. Native Designer is not installed or tested.

## Source provenance
Original archive retrieved from the retained workspace copy with verified
Library file identity and version 0. Archive size 258,408 bytes; SHA-256:
39509c321d3f6154c4bc5a0276f9ace47ad540dcd3c68d32a26a39eb993a1ef5.
All 29 original paths were extracted and inspected. No original file is
included/overwritten by this extension; packaging checks verify original
bytes match the archive.

## Fixtures
| Fixture | Input | Accepted | Rejected | Rule failures |
|--|--:|--:|--:|--:|
| clean_baseline | 9951 | 9951 | 0 | 0 |
| corrupted_batch | 9968 | 9951 | 17 | 18 |
| missing_target | 1 | 0 | 1 | 1 |
| incremental_batch (prior to promotion) | 13 | 13 | 0 | 0 |
| rollback_batch (prior to injection) | 13 | 13 | 0 | 0 |

Every corruption row and rule-field identity matched its independent
manifest. All 17 rule codes exercised across corrupted and missing-target
fixtures; 0 clean baseline records falsely rejected. Reference output
comparator accepted known equivalent fixture exports and rejected a tampered
accepted row; this does NOT establish native Alteryx execution.

## PostgreSQL lifecycle
- Initial schema, load and additive migration passed. Second init did not
  reseed lab.
- Clean/dirty/missing-target reference audits stored raw records, decisions,
  error details, rule metrics and exact reconciliations.
- First incremental run added 12 sales lines, 12 orders, 1 return, USD
  1,200 revenue and USD 215 profit to lab only.
- Byte-identical replay returned same batch UUID, did not add rows.
- Altered metadata bytes with same natural keys was REJECTED: 13/13.
- Deliberate failure after sales insert rolled back lab, raw rows, decisions
  and reconciliation; separate FAILED audit persisted. Full table sets
  identical before vs after failure. Successful retry committed another
  12 lines and 1 return.
- Exact Phase 1 rows matched baseline on every gate.
- Persisted reconciliation contained no failing checks.

| Metric | Original before/after | Lab after incremental | Lab after successful rollback retry |
|--|--:|--:|--:|
| Lines | 9576 | 9588 | 9600 |
| Orders | 4800 | 4812 | 4824 |
| Returns | 279 | 280 | 281 |
| Targets | 96 | 96 | 96 |
| Revenue USD | 5655739.35 | 5656939.35 | 5658139.35 |
| Profit USD | 1073090.37 | 1073305.37 | 1073520.37 |

## Pending
User-side Windows test, Designer activation, native implementation and actual
native output execution/parity. No Phase 3. No measured throughput claim.
