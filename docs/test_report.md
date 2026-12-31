# Phase 1 validation record

Executed in a temporary Linux PostgreSQL 16.2 instance (Python 3.12). Windows verification remains a user-side gate.

Seven Python tests include six data-contract tests and a representative .xlsx adapter fixture. The actual Tableau workbook and .xls adapter were not tested.

Database execution record:
~~~text
Live PostgreSQL version: 160002
PASS: PostgreSQL connection, tables, indexes and views initialized.
Staged dim_customer: 600
Staged dim_product: 60
Staged dim_location: 8
Staged dim_date: 736
Staged fact_orders: 4,800
Staged fact_sales: 9,576
Staged fact_returns: 279
Staged fact_targets: 96
PASS: Snapshot committed atomically.
{'lines': 9576, 'orders': 4800, 'returns': 279, 'targets': 96, 'revenue': Decimal('5655739.35'), 'profit': Decimal('1073090.37')}
PASS | dim_customer exact matching rows: DB=600; source=600
PASS | dim_customer unexpected rows: DB=0; source=0
PASS | dim_product exact matching rows: DB=60; source=60
PASS | dim_product unexpected rows: DB=0; source=0
PASS | dim_location exact matching rows: DB=8; source=8
PASS | dim_location unexpected rows: DB=0; source=0
PASS | dim_date exact matching rows: DB=736; source=736
PASS | dim_date unexpected rows: DB=0; source=0
PASS | fact_orders exact matching rows: DB=4800; source=4800
PASS | fact_orders unexpected rows: DB=0; source=0
PASS | fact_sales exact matching rows: DB=9576; source=9576
PASS | fact_sales unexpected rows: DB=0; source=0
PASS | fact_returns exact matching rows: DB=279; source=279
PASS | fact_returns unexpected rows: DB=0; source=0
PASS | fact_targets exact matching rows: DB=96; source=96
PASS | fact_targets unexpected rows: DB=0; source=0
PASS | data provenance: DB=[('synthetic_demo', 'synthetic_plan', 'USD')]; source=[('synthetic_demo', 'synthetic_plan', 'USD')]
PASS | sales view lines: DB=9576; source=9576
PASS | sales view orders: DB=4800; source=4800
PASS | sales view revenue: DB=5655739.35; source=5655739.35
PASS | sales view profit: DB=1073090.37; source=1073090.37
PASS | sales view returns: DB=279; source=279
PASS | sales view unique keys: DB=9576; source=9576
PASS | order view counts: DB=(4800, 279); source=(4800, 279)
PASS | monthly region totals: DB=(Decimal('5655739.35'), Decimal('1073090.37'), Decimal('4800'), Decimal('4765580.00'), 96); source=(Decimal('5655739.35'), Decimal('1073090.37'), 4800, Decimal('4765580.00'), 96)
PHASE 1 PASSED: complete source-to-warehouse and KPI reconciliation.
PASS: duplicate snapshot blocked Warehouse already has a snapshot. Use --replace ONLY if you intend to replace all OptiMargin data.
Staged dim_customer: 600
Staged dim_product: 60
Staged dim_location: 8
Staged dim_date: 736
Staged fact_orders: 4,800
Staged fact_sales: 9,576
Staged fact_returns: 279
Staged fact_targets: 96
PASS: Snapshot committed atomically.
{'lines': 9576, 'orders': 4800, 'returns': 279, 'targets': 96, 'revenue': Decimal('5655739.35'), 'profit': Decimal('1073090.37')}
PASS | dim_customer exact matching rows: DB=600; source=600
PASS | dim_customer unexpected rows: DB=0; source=0
PASS | dim_product exact matching rows: DB=60; source=60
PASS | dim_product unexpected rows: DB=0; source=0
PASS | dim_location exact matching rows: DB=8; source=8
PASS | dim_location unexpected rows: DB=0; source=0
PASS | dim_date exact matching rows: DB=736; source=736
PASS | dim_date unexpected rows: DB=0; source=0
PASS | fact_orders exact matching rows: DB=4800; source=4800
PASS | fact_orders unexpected rows: DB=0; source=0
PASS | fact_sales exact matching rows: DB=9576; source=9576
PASS | fact_sales unexpected rows: DB=0; source=0
PASS | fact_returns exact matching rows: DB=279; source=279
PASS | fact_returns unexpected rows: DB=0; source=0
PASS | fact_targets exact matching rows: DB=96; source=96
PASS | fact_targets unexpected rows: DB=0; source=0
PASS | data provenance: DB=[('synthetic_demo', 'synthetic_plan', 'USD')]; source=[('synthetic_demo', 'synthetic_plan', 'USD')]
PASS | sales view lines: DB=9576; source=9576
PASS | sales view orders: DB=4800; source=4800
PASS | sales view revenue: DB=5655739.35; source=5655739.35
PASS | sales view profit: DB=1073090.37; source=1073090.37
PASS | sales view returns: DB=279; source=279
PASS | sales view unique keys: DB=9576; source=9576
PASS | order view counts: DB=(4800, 279); source=(4800, 279)
PASS | monthly region totals: DB=(Decimal('5655739.35'), Decimal('1073090.37'), Decimal('4800'), Decimal('4765580.00'), 96); source=(Decimal('5655739.35'), Decimal('1073090.37'), 4800, Decimal('4765580.00'), 96)
PHASE 1 PASSED: complete source-to-warehouse and KPI reconciliation.
PASS: 7 analytical SQL statements executed
~~~
