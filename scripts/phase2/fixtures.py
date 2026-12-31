"""Reproducible adversarial inputs; baseline directory is read-only."""
import argparse,json,shutil
from pathlib import Path
from scripts.model import ROOT,DEFAULT_DATA,write_csv
from .validator import read_batch,FIELDS,by_file,validate,signature,batch_hash
OUT=ROOT/"data"/"phase2"

def emit(folder,data,meta,manifest):
    folder.mkdir(parents=True,exist_ok=True)
    for f,fields in FIELDS.items():write_csv(folder/f,fields,data[f])
    (folder/"metadata.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    (folder/"expected_errors.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")

def generate(base=DEFAULT_DATA,out=OUT):
    rows,meta=read_batch(base)
    base_data={f:[r.payload for r in rows if r.file==f] for f in FIELDS}
    if out.resolve()==base.resolve() or base.resolve() in out.resolve().parents or out.resolve() in base.resolve().parents:
        raise ValueError("Fixture output must be separate from baseline")
    emit(out/"clean_baseline",base_data,meta,[])
    data={f:[dict(p) for p in a] for f,a in base_data.items()}
    expected=[]
    def inject(file,p,code,field):
        data[file].append(p);expected.append(dict(source_file=file,source_row_number=len(data[file])+1,rule_code=code,field_name=field))
    first=data["orders.csv"][0]
    inject("orders.csv",dict(first),"DQ001","sales_line_id")
    mods=[("DQ002","order_id",""),("DQ003","customer_id",""),("DQ004","sales","-1.00"),("DQ005","quantity","0"),
          ("DQ006","discount","1.1"),("DQ007","discount","-0.1"),("DQ008","order_date","2025-99-99"),
          ("DQ009","ship_date","2000-01-01"),("DQ010","profit","not-money"),("DQ015","product_name","")]
    for i,(code,field,value) in enumerate(mods,1):
        p=dict(first,sales_line_id=f"BAD-{i}",order_id=f"BAD-ORDER-{i}")
        # Product name blank would also conflict with known product ID; use a new product ID.
        if code=="DQ015":p["product_id"]="BAD-PRODUCT"
        p[field]=value;inject("orders.csv",p,code,field)
    inject("orders.csv",dict(first,sales_line_id="BAD-HEADER",ship_mode="Conflict"),"DQ013","order_id")
    inject("orders.csv",dict(first,sales_line_id="BAD-DIM",order_id="BAD-DIM-ORDER",customer_name="Conflict"),"DQ016","customer_id")
    inject("returns.csv",{"order_id":"NO-SUCH-ORDER"},"DQ011","order_id")
    inject("targets.csv",dict(data["targets.csv"][0]),"DQ012","month_start")
    inject("targets.csv",dict(data["targets.csv"][0],month_start="2026-02-02"),"DQ017","month_start")
    # One multi-rule row; expected manifest is independently constructed.
    p=dict(first,sales_line_id="BAD-MULTI",order_id="BAD-MULTI-ORDER",quantity="-2",discount="2")
    inject("orders.csv",p,"DQ005","quantity")
    expected.append(dict(source_file="orders.csv",source_row_number=len(data["orders.csv"])+1,rule_code="DQ006",field_name="discount"))
    emit(out/"corrupted_batch",data,meta,expected)
    missing={f:[] for f in FIELDS};missing["orders.csv"]=[dict(first)]
    emit(out/"missing_target",missing,meta,[dict(source_file="orders.csv",source_row_number=2,rule_code="DQ014",field_name="order_date")])
    # New independent orders, reuse existing month-region targets and dimensions.
    inc={f:[] for f in FIELDS}
    for i,p in enumerate(base_data["orders.csv"][:12],1):
        inc["orders.csv"].append(dict(p,sales_line_id=f"INC-2026-{i:03}",order_id=f"INC-ORDER-{i:03}",sales="100.00",profit="-5.00" if i==1 else "20.00",quantity="1",discount="0.10"))
    inc["returns.csv"]=[{"order_id":"INC-ORDER-001"}]
    emit(out/"incremental_batch",inc,meta,[])
    # Distinct valid batch used for intentional mid-promotion rollback.
    rollback={f:[dict(p) for p in v] for f,v in inc.items()}
    for p in rollback["orders.csv"]:
        p["sales_line_id"]="RB-"+p["sales_line_id"];p["order_id"]="RB-"+p["order_id"]
    rollback["returns.csv"]=[{"order_id":"RB-INC-ORDER-001"}]
    emit(out/"rollback_batch",rollback,meta,[])
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--base",type=Path,default=DEFAULT_DATA);p.add_argument("--out",type=Path,default=OUT)
    a=p.parse_args();print("Generated:",generate(a.base,a.out))
