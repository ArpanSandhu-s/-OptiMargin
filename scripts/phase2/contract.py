"""File-based handoff; does not invoke Designer or claim native execution."""
import argparse,csv
from pathlib import Path
from scripts.model import write_csv
from .validator import FIELDS,read_batch,validate,normalize,signature

ID="source_row_number"
ERROR_FIELDS=["source_file",ID,"rule_code","field_name","error_message"]

def output_name(file):return "accepted_"+file

def export_batch(folder,output,context=None):
    rows,meta=read_batch(folder)
    accepted,errors=validate(rows,meta,context)
    for file,fields in FIELDS.items():
        write_csv(output/"input"/file,[ID,*fields],({ID:r.number,**r.payload} for r in rows if r.file==file))
        write_csv(output/"reference"/output_name(file),[ID,*fields],({ID:n,**p} for (f,n),p in sorted(accepted.items()) if f==file))
    write_csv(output/"reference"/"validation_errors.csv",ERROR_FIELDS,errors)
    (output/"input"/"metadata.json").write_bytes((folder/"metadata.json").read_bytes())
    (output/"native_output").mkdir(exist_ok=True)
    if context is not None:
        for file,fields in FIELDS.items():write_csv(output/"context"/file,fields,context[file])
    print(f"Exported {len(rows)} input rows; reference {len(accepted)} accepted, {len(errors)} rule failures.")

def records(path,fields):
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f,strict=True)
        if reader.fieldnames!=fields:raise ValueError(f"Incorrect header: {path}")
        for r in reader:
            if None in r or any(v is None for v in r.values()):raise ValueError(f"Malformed output: {path}")
            yield r

def compare_native(output,accepted,errors):
    actual={}
    for file,fields in FIELDS.items():
        for p in records(output/output_name(file),[ID,*fields]):
            key=(file,int(p.pop(ID)))
            if key in actual:raise ValueError(f"Duplicate accepted output: {key}")
            # Allow different decimal display scales, but not altered normalized values.
            actual[key]=normalize(file,p)
    actual_errors=list(records(output/"validation_errors.csv",ERROR_FIELDS))
    actual_sig=signature(actual_errors);expected_sig=signature(errors)
    if len(actual_sig)!=len(actual_errors):raise ValueError("Duplicate error output")
    if actual!=accepted or actual_sig!=expected_sig:
        raise ValueError(f"Native output mismatch: accepted missing/different={sum(actual.get(k)!=v for k,v in accepted.items())}, extra={len(actual.keys()-accepted.keys())}; errors missing={len(expected_sig-actual_sig)}, extra={len(actual_sig-expected_sig)}")
    print("PASS: external accepted rows and rule/field identities equal Python reference.")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("batch",type=Path);p.add_argument("output",type=Path);p.add_argument("--compare",action="store_true");p.add_argument("--mode",choices=["audit","incremental"],default="audit")
    a=p.parse_args();context=None
    if a.mode=="incremental":
        from scripts.db import connect
        from .pipeline import context_rows,assert_baseline
        with connect() as conn,conn.cursor() as cur:
            cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            assert_baseline(cur);context=context_rows(cur)
    if a.compare:
        rows,meta=read_batch(a.batch);compare_native(a.output,*validate(rows,meta,context))
    else:export_batch(a.batch,a.output,context)
