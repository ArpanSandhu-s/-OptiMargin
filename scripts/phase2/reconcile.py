"""Read-only reconciliation report and Phase 1 integrity gate."""
import argparse,json
from scripts.db import connect
from .pipeline import assert_baseline,view_metrics,LAB,BASE

def report(batch=None):
    with connect() as conn,conn.cursor() as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        assert_baseline(cur)
        print("PASS: Phase 1 exact baseline unchanged")
        print("Baseline:",view_metrics(cur,BASE));print("Lab:",view_metrics(cur,LAB))
        cur.execute("SELECT batch_id,source_name,mode,status,input_rows,accepted_rows,rejected_rows FROM om_etl.v_pipeline_summary WHERE (%s::uuid IS NULL OR batch_id=%s::uuid) ORDER BY started_at",(batch,batch))
        for r in cur.fetchall():print(*r,sep=" | ")
        cur.execute("SELECT batch_id,metric_name,expected_value,actual_value,passed FROM om_etl.reconciliation WHERE (%s::uuid IS NULL OR batch_id=%s::uuid) ORDER BY batch_id,metric_name",(batch,batch))
        results=cur.fetchall()
        for r in results:print(*r,sep=" | ")
        if not results:raise SystemExit("No reconciliation rows found; run a batch first.")
        if not all(r[-1] for r in results):raise SystemExit("FAIL: reconciliation")
        print("PASS: all persisted reconciliation checks")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--batch");report(p.parse_args().batch)
