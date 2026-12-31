"""Transactional audit and append-only lab promotion. Never writes to optimargin."""
import argparse,json,tempfile,uuid
from pathlib import Path
from decimal import Decimal
from collections import Counter,defaultdict
from psycopg.types.json import Jsonb
from scripts.db import connect
from scripts.model import ROOT,DEFAULT_DATA,read_dataset,metrics,write_csv
from scripts.load_warehouse import COLUMNS
from .validator import FIELDS,RULES,read_batch,batch_hash,validate,by_file
from .contract import compare_native

LAB="optimargin_lab"
BASE="optimargin"
LOCK=872104256
GOLD={"lines":9576,"orders":4800,"returns":279,"targets":96,"revenue":Decimal("5655739.35"),"profit":Decimal("1073090.37")}
KEY_COLS={"fact_targets":2}
QUALIFIED=", ".join(f"{LAB}.{name}" for name in COLUMNS)+f", {LAB}.dataset_metadata"

def table_rows(cur,schema):
    data={}
    for name,columns in COLUMNS.items():
        cur.execute(f"SELECT {columns} FROM {schema}.{name}")
        data[name]={tuple(r[:KEY_COLS.get(name,1)]) if name=="fact_targets" else r[0]:tuple(r) for r in cur.fetchall()}
    return data

def provenance(cur,schema):
    cur.execute(f"SELECT source,target_source,currency FROM {schema}.dataset_metadata")
    return cur.fetchall()

def assert_baseline(cur):
    cur.execute("LOCK TABLE "+", ".join(f"{BASE}.{name}" for name in COLUMNS)+f", {BASE}.dataset_metadata IN ACCESS SHARE MODE")
    expected,meta=read_dataset(DEFAULT_DATA)
    if metrics(expected)!=GOLD:raise ValueError("Local baseline file totals differ from verified Phase 1")
    actual=table_rows(cur,BASE)
    if actual!=expected or provenance(cur,BASE)!=[(meta["source"],meta["target_source"],meta["currency"])]:
        raise ValueError("Phase 1 warehouse does not exactly match original clean CSVs; stop and inspect")
    return expected,meta

def copy_rows(cur,schema,name,rows):
    with cur.copy(f"COPY {schema}.{name} ({COLUMNS[name]}) FROM STDIN") as cp:
        for row in rows:cp.write_row(row)

def initialize():
    with connect() as conn,conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)",(LOCK,))
        expected,meta=assert_baseline(cur)
        cur.execute((ROOT/"database/migrations/002_etl_infrastructure.sql").read_text())
        cur.execute((ROOT/"database/schema.sql").read_text().replace("optimargin",LAB))
        cur.execute("LOCK TABLE "+QUALIFIED+" IN ACCESS EXCLUSIVE MODE")
        p=provenance(cur,LAB)
        if not p:
            if any(table_rows(cur,LAB).values()):raise ValueError("Lab partially populated; do not overwrite")
            for name in COLUMNS:copy_rows(cur,LAB,name,expected[name].values())
            cur.execute(f"INSERT INTO {LAB}.dataset_metadata(source,target_source,currency) VALUES(%s,%s,%s)",(meta["source"],meta["target_source"],meta["currency"]))
            assert table_rows(cur,LAB)==expected
            print("PASS: seeded lab from exact verified baseline")
        else:
            if p!=[(meta["source"],meta["target_source"],meta["currency"])]:raise ValueError("Lab metadata mismatch")
            existing=table_rows(cur,LAB)
            if any(any(existing[n].get(k)!=v for k,v in table.items()) for n,table in expected.items()):raise ValueError("Lab baseline subset not intact")
            print("PASS: existing lab kept intact (no reseed)")
    print("PASS: additive migration and original Phase 1 baseline check")

def context_rows(cur):
    result={}
    for file,fields in FIELDS.items():
        if file=="orders.csv":query=f"SELECT {','.join(fields)} FROM {LAB}.v_sales_detail ORDER BY sales_line_id"
        elif file=="returns.csv":query=f"SELECT order_id FROM {LAB}.fact_returns ORDER BY order_id"
        else:query=f"SELECT {','.join(fields)} FROM {LAB}.fact_targets ORDER BY month_start,region"
        cur.execute(query);result[file]=[dict(zip(fields,map(str,r))) for r in cur.fetchall()]
    return result

def canonical(data,meta):
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for f,fields in FIELDS.items(): write_csv(folder/f,fields,data[f])
        (folder/"metadata.json").write_text(json.dumps(meta),encoding="utf-8")
        return read_dataset(folder)[0]

def reconciliation(cur,batch,name,expected,actual):
    cur.execute("INSERT INTO om_etl.reconciliation(batch_id,metric_name,expected_value,actual_value) VALUES(%s,%s,%s,%s)",(batch,name,expected,actual))
    if expected!=actual:raise RuntimeError(f"Reconciliation failed: {name}: {expected} vs {actual}")

def view_metrics(cur,schema):
    cur.execute(f"SELECT COUNT(*),COUNT(DISTINCT order_id),COALESCE(SUM(sales),0),COALESCE(SUM(profit),0),COUNT(DISTINCT order_id) FILTER(WHERE returned) FROM {schema}.v_sales_detail")
    lines,orders,revenue,profit,returns=cur.fetchone()
    cur.execute(f"SELECT COUNT(*) FROM {schema}.fact_targets");targets=cur.fetchone()[0]
    return dict(lines=lines,orders=orders,revenue=revenue,profit=profit,returns=returns,targets=targets)

def log_records(cur,batch,rows,accepted,errors):
    from collections import defaultdict
    grouped=defaultdict(list)
    for e in errors:grouped[(e["source_file"],e["source_row_number"])].append(e)
    raw_values=[(batch,r.file,r.number,Jsonb(r.payload)) for r in rows]
    with cur.copy("COPY om_staging.raw_records(batch_id,source_file,source_row_number,raw_payload) FROM STDIN") as cp:
        for v in raw_values:cp.write_row(v)
    cur.execute("SELECT raw_id,source_file,source_row_number FROM om_staging.raw_records WHERE batch_id=%s",(batch,))
    keys={(f,n):rid for rid,f,n in cur.fetchall()}
    with cur.copy("COPY om_staging.decisions(raw_id,accepted,normalized_payload) FROM STDIN") as cp:
        for k,rid in keys.items():cp.write_row((rid,k in accepted,Jsonb(accepted[k]) if k in accepted else None))
    with cur.copy("COPY om_etl.validation_errors(raw_id,rule_code,field_name,error_message) FROM STDIN") as cp:
        for e in errors:cp.write_row((keys[e["source_file"],e["source_row_number"]],e["rule_code"],e["field_name"],e["error_message"]))
    file_counts=Counter(r.file for r in rows)
    for code,(file,_) in RULES.items():
        failed={(e["source_file"],e["source_row_number"]) for e in errors if e["rule_code"]==code}
        cur.execute("INSERT INTO om_etl.quality_metrics(batch_id,rule_code,checked_rows,failed_rows) VALUES(%s,%s,%s,%s)",(batch,code,file_counts[file],len(failed)))
    cur.execute("SELECT COUNT(*),COUNT(*) FILTER(WHERE d.accepted),COUNT(*) FILTER(WHERE NOT d.accepted) FROM om_staging.raw_records r JOIN om_staging.decisions d USING(raw_id) WHERE batch_id=%s",(batch,))
    for name,expected,actual in zip(("input_rows","accepted_rows","rejected_rows"),(len(rows),len(accepted),len(rows)-len(accepted)),cur.fetchone()):
        reconciliation(cur,batch,name,expected,actual)
    cur.execute("SELECT r.source_file,r.source_row_number,r.raw_payload,d.normalized_payload FROM om_staging.raw_records r JOIN om_staging.decisions d USING(raw_id) WHERE r.batch_id=%s",(batch,))
    actual_rows={(f,n):(raw,norm) for f,n,raw,norm in cur.fetchall()}
    expected_rows={(r.file,r.number):(r.payload,accepted.get((r.file,r.number))) for r in rows}
    reconciliation(cur,batch,"exact_staged_payload_mismatches",0,sum(actual_rows.get(k)!=v for k,v in expected_rows.items())+len(actual_rows.keys()-expected_rows.keys()))
    cur.execute("SELECT r.source_file,r.source_row_number,e.rule_code,e.field_name,e.error_message FROM om_etl.validation_errors e JOIN om_staging.raw_records r USING(raw_id) WHERE r.batch_id=%s",(batch,))
    actual_errors=set(cur.fetchall())
    expected_errors={(e["source_file"],e["source_row_number"],e["rule_code"],e["field_name"],e["error_message"]) for e in errors}
    reconciliation(cur,batch,"exact_error_mismatches",0,len(actual_errors^expected_errors))
    cur.execute("SELECT COUNT(*) FROM om_etl.validation_errors e JOIN om_staging.raw_records r USING(raw_id) WHERE r.batch_id=%s",(batch,))
    reconciliation(cur,batch,"rule_failures",len(errors),cur.fetchone()[0])
    cur.execute("SELECT COUNT(*) FROM om_etl.quarantine q WHERE q.batch_id=%s AND NOT EXISTS (SELECT 1 FROM om_etl.validation_errors e WHERE e.raw_id=q.raw_id)",(batch,))
    reconciliation(cur,batch,"unexplained_rejections",0,cur.fetchone()[0])
    sales=[p for (file,n),p in accepted.items() if file=="orders.csv"]
    cur.execute("""SELECT COUNT(*),COALESCE(SUM((d.normalized_payload->>'sales')::numeric),0),
 COALESCE(SUM((d.normalized_payload->>'profit')::numeric),0),COUNT(DISTINCT d.normalized_payload->>'order_id')
 FROM om_staging.decisions d JOIN om_staging.raw_records r USING(raw_id)
 WHERE r.batch_id=%s AND d.accepted AND r.source_file='orders.csv'""",(batch,))
    for name,expected,actual in zip(("accepted_sales_lines","accepted_revenue","accepted_profit","accepted_distinct_orders"),
        (len(sales),sum(Decimal(p["sales"]) for p in sales),sum(Decimal(p["profit"]) for p in sales),len({p["order_id"] for p in sales})),cur.fetchone()):
        reconciliation(cur,batch,name,expected,actual)

def run(folder,mode="audit",native_output=None,fail_after_sales=False):
    if fail_after_sales and mode!="incremental":raise ValueError("Failure injection only supported for lab incremental")
    digest=batch_hash(folder);rows,meta=read_batch(folder)
    if batch_hash(folder)!=digest:raise ValueError("Batch files changed during read; retry with stable files")
    engine="alteryx_output_verified" if native_output else "python_reference"
    batch=uuid.uuid4()
    registered=False
    try:
        with connect() as conn,conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(%s)",(LOCK,))
            assert_baseline(cur)
            if mode=="incremental":
                cur.execute("LOCK TABLE "+QUALIFIED+" IN ACCESS EXCLUSIVE MODE")
            cur.execute("SELECT batch_id,status FROM om_etl.batch_runs WHERE mode=%s AND engine=%s AND source_hash=%s AND status IN ('COMPLETED','REJECTED')",(mode,engine,digest))
            prior=cur.fetchone()
            if prior:
                print(f"IDEMPOTENT REPLAY: {prior[0]} {prior[1]}")
                return dict(batch_id=str(prior[0]),status=prior[1],replay=True)
            cur.execute("INSERT INTO om_etl.batch_runs(batch_id,source_name,source_hash,mode,engine,status) VALUES(%s,%s,%s,%s,%s,'RUNNING')",(batch,folder.name,digest,mode,engine))
            registered=True
            context=context_rows(cur) if mode=="incremental" else None
            if context is not None and provenance(cur,LAB)!=[(meta["source"],meta["target_source"],meta["currency"])]:
                raise ValueError("Incremental metadata differs from lab")
            accepted,errors=validate(rows,meta,context)
            if native_output:compare_native(native_output,accepted,errors)
            log_records(cur,batch,rows,accepted,errors)
            status="COMPLETED"
            if mode=="incremental":
                if errors:status="REJECTED"
                else:
                    before=table_rows(cur,LAB)
                    additions=by_file(accepted)
                    expected=canonical({f:context[f]+additions[f] for f in FIELDS},meta)
                    for name,prior_rows in before.items():
                        if any(expected[name].get(k)!=v for k,v in prior_rows.items()):raise RuntimeError("Append would change an existing row")
                    for name in COLUMNS:
                        copy_rows(cur,LAB,name,(v for k,v in expected[name].items() if k not in before[name]))
                        if fail_after_sales and name=="fact_sales":raise RuntimeError("INTENTIONAL ROLLBACK after fact_sales")
                    actual=table_rows(cur,LAB)
                    if actual!=expected:raise RuntimeError("Lab row reconciliation failed")
                    expected_metrics=metrics(expected);actual_metrics=view_metrics(cur,LAB)
                    for k,v in expected_metrics.items():reconciliation(cur,batch,"lab_"+k,v,actual_metrics[k])
                    cur.execute(f"SELECT SUM(revenue),SUM(profit),SUM(order_count),COUNT(*) FROM {LAB}.v_monthly_region")
                    for k,v in zip(("revenue","profit","orders","targets"),cur.fetchone()):
                        reconciliation(cur,batch,"lab_monthly_"+k,expected_metrics[k],v)
            # Preserve golden baseline even when lab data changes.
            assert_baseline(cur)
            baseline_metrics=view_metrics(cur,BASE)
            for k,v in GOLD.items():reconciliation(cur,batch,"baseline_"+k,v,baseline_metrics[k])
            cur.execute("UPDATE om_etl.batch_runs SET status=%s,completed_at=clock_timestamp(),input_rows=%s,accepted_rows=%s,rejected_rows=%s WHERE batch_id=%s",(status,len(rows),len(accepted),len(rows)-len(accepted),batch))
        result=dict(batch_id=str(batch),status=status,replay=False,input=len(rows),accepted=len(accepted),rejected=len(rows)-len(accepted),errors=len(errors))
        print(json.dumps(result));return result
    except Exception as exc:
        # Failed promotion and associated staged data rolled back; persist failure metadata separately.
        if registered:
            with connect() as conn,conn.cursor() as cur:
                cur.execute("INSERT INTO om_etl.batch_runs(batch_id,source_name,source_hash,mode,engine,status,completed_at,error_message) VALUES(%s,%s,%s,%s,%s,'FAILED',clock_timestamp(),%s)",(batch,folder.name,digest,mode,engine,str(exc)[:1000]))
        raise

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("init")
    r=sub.add_parser("run");r.add_argument("batch",type=Path);r.add_argument("--mode",choices=["audit","incremental"],default="audit");r.add_argument("--alteryx-output",type=Path);r.add_argument("--fail-after-sales",action="store_true")
    a=p.parse_args()
    if a.command=="init":initialize()
    else:run(a.batch,a.mode,a.alteryx_output,a.fail_after_sales)

if __name__=="__main__":main()
