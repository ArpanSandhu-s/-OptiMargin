"""Verify every generated fixture against independent expected-error manifest."""
import argparse,json
from pathlib import Path
from .fixtures import OUT
from .validator import read_batch,validate,signature,by_file,FIELDS
def verify(root):
    reference=None
    for name in ("clean_baseline","corrupted_batch","missing_target","incremental_batch","rollback_batch"):
        folder=root/name;rows,meta=read_batch(folder)
        ctx=by_file(reference) if name in ("incremental_batch","rollback_batch") else None
        accepted,errors=validate(rows,meta,ctx)
        expected=json.loads((folder/"expected_errors.json").read_text())
        if signature(errors)!=signature(expected):raise SystemExit(f"FAIL {name}: errors do not match manifest")
        rejected={(e["source_file"],e["source_row_number"]) for e in errors}
        keys={(r.file,r.number) for r in rows}
        if keys!=set(accepted)|rejected or set(accepted)&rejected:raise SystemExit(f"FAIL {name}: partition")
        if name=="clean_baseline":reference=accepted
        if name=="corrupted_batch" and accepted!=reference:raise SystemExit("FAIL: valid baseline changed")
        print(f"PASS {name}: {len(rows)} input, {len(accepted)} accepted, {len(rejected)} rejected, {len(errors)} rule failures")
    print("PHASE 2B REFERENCE FIXTURES PASSED")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,default=OUT);verify(p.parse_args().root)
