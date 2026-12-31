"""Reconcile raw CSV data with PostgreSQL rows and analytical views."""
import argparse
from pathlib import Path
from .db import connect
from .model import DEFAULT_DATA, read_dataset, metrics
from .load_warehouse import COLUMNS

def verify(folder):
    tables,meta=read_dataset(folder)
    expected=metrics(tables)
    errors=[]
    def check(name, actual, wanted):
        ok=actual==wanted
        print(f"{'PASS' if ok else 'FAIL'} | {name}: DB={actual}; source={wanted}")
        if not ok: errors.append(name)
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        for name,columns in COLUMNS.items():
            cur.execute(f"SELECT {columns} FROM optimargin.{name}")
            actual=set(tuple(row) for row in cur.fetchall()); wanted=set(tables[name].values())
            check(name+" exact matching rows",len(actual & wanted),len(wanted))
            check(name+" unexpected rows",len(actual-wanted),0)
        cur.execute("SELECT source,target_source,currency FROM optimargin.dataset_metadata")
        check("data provenance",cur.fetchall(),[(meta["source"],meta["target_source"],meta["currency"])])
        cur.execute("SELECT COUNT(*), COUNT(DISTINCT sales_line_id), COUNT(DISTINCT order_id), SUM(sales), SUM(profit), COUNT(DISTINCT order_id) FILTER(WHERE returned) FROM optimargin.v_sales_detail")
        lines,unique,orders,revenue,profit,returns=cur.fetchone()
        for k,v in [("lines",lines),("orders",orders),("revenue",revenue),("profit",profit),("returns",returns)]:check("sales view "+k,v,expected[k])
        check("sales view unique keys",unique,lines)
        cur.execute("SELECT COUNT(*),COUNT(*) FILTER(WHERE returned) FROM optimargin.v_order_detail")
        check("order view counts",cur.fetchone(),(expected["orders"],expected["returns"]))
        cur.execute("SELECT SUM(revenue),SUM(profit),SUM(order_count),SUM(revenue_target),COUNT(*) FROM optimargin.v_monthly_region")
        actual=cur.fetchone()
        wanted=(expected["revenue"],expected["profit"],expected["orders"],sum(v[2] for v in tables["fact_targets"].values()),expected["targets"])
        check("monthly region totals",actual,wanted)
    if errors: raise SystemExit("PHASE 1 FAILED: "+", ".join(errors))
    print("PHASE 1 PASSED: complete source-to-warehouse and KPI reconciliation.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,default=DEFAULT_DATA)
    verify(p.parse_args().data)
