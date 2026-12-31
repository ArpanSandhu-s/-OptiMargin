"""Reference pipeline; operates on CSV strings and has no database dependency."""
import csv, hashlib, json, re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from collections import Counter, defaultdict
from scripts.model import LINE_FIELDS, RETURN_FIELDS, TARGET_FIELDS, amount

FIELDS={"orders.csv":LINE_FIELDS,"returns.csv":RETURN_FIELDS,"targets.csv":TARGET_FIELDS}
RULES={
 "DQ001":("orders.csv","Duplicate line ID"),
 "DQ002":("orders.csv","Missing order ID"),
 "DQ003":("orders.csv","Missing customer ID"),
 "DQ004":("orders.csv","Negative sales"),
 "DQ005":("orders.csv","Invalid quantity"),
 "DQ006":("orders.csv","Discount above 1"),
 "DQ007":("orders.csv","Negative discount"),
 "DQ008":("orders.csv","Invalid date"),
 "DQ009":("orders.csv","Ship date before order date"),
 "DQ010":("orders.csv","Invalid numeric financial value"),
 "DQ011":("returns.csv","Unknown or duplicate return"),
 "DQ012":("targets.csv","Duplicate target"),
 "DQ013":("orders.csv","Conflicting order header"),
 "DQ014":("orders.csv","Missing monthly regional target"),
 "DQ015":("orders.csv","Other missing required field"),
 "DQ016":("orders.csv","Conflicting customer or product"),
 "DQ017":("targets.csv","Invalid target"),
}
@dataclass(frozen=True)
class Row:
    file:str
    number:int
    payload:dict

def read_batch(folder):
    meta=json.loads((folder/"metadata.json").read_text(encoding="utf-8"))
    if meta.get("currency")!="USD" or not meta.get("source") or not meta.get("target_source"):
        raise ValueError("metadata must specify source, USD and target_source")
    rows=[]
    for file,fields in FIELDS.items():
        with (folder/file).open(encoding="utf-8-sig",newline="") as f:
            reader=csv.DictReader(f,strict=True)
            if reader.fieldnames!=fields: raise ValueError(f"{file}: incompatible header")
            for n,r in enumerate(reader,2):
                if None in r or any(v is None for v in r.values()):
                    raise ValueError(f"{file}: malformed CSV record {n}; batch rejected before staging")
                rows.append(Row(file,n,r))
    if not rows: raise ValueError("Empty batch")
    return rows,meta

def batch_hash(folder):
    h=hashlib.sha256()
    for file in [*FIELDS,"metadata.json"]:
        h.update(file.encode()+b"\0"+hashlib.sha256((folder/file).read_bytes()).digest())
    return h.hexdigest()

def iso(s):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",s): raise ValueError("Expected ISO date")
    return date.fromisoformat(s)

def numeric(s):
    # Phase 1 rounding semantics, but refuse malformed/nonfinite and overflowing amounts.
    d=Decimal(s)
    if not d.is_finite(): raise ValueError("Not finite")
    return d

def money(s):
    d=amount(s)
    if abs(d)>=Decimal("10000000000000000"): raise ValueError("Amount out of range")
    return format(d,".2f")

def normalize(file,p):
    p={k:str(v).strip() for k,v in p.items()}
    if file=="orders.csv":
        for k in ("sales","profit"): p[k]=money(p[k])
        p["discount"]=format(numeric(p["discount"]).quantize(Decimal("0.000001")),".6f")
        p["quantity"]=str(int(p["quantity"]))
    elif file=="targets.csv": p["revenue_target"]=money(p["revenue_target"])
    return p

def order_header(p):
    return tuple(p[k] for k in ("customer_id","country","region","state","city","order_date","ship_date","ship_mode"))
def customer(p): return (p["customer_name"],p["segment"])
def product(p): return tuple(p[k] for k in ("source_product_id","product_name","category","subcategory"))
def target_key(p): return p["month_start"],p["region"]

def validate(rows,meta,context=None):
    """First valid record wins, in stable CSV order. Context is committed lab records.
    Targets are evaluated first; returns after accepted order headers.
    """
    context=context or {f:[] for f in FIELDS}
    accepted={}; errors=[]
    ids={p["sales_line_id"] for p in context["orders.csv"]}
    orders={p["order_id"]:order_header(p) for p in context["orders.csv"]}
    customers={p["customer_id"]:customer(p) for p in context["orders.csv"]}
    products={p["product_id"]:product(p) for p in context["orders.csv"]}
    returns={p["order_id"] for p in context["returns.csv"]}
    targets={target_key(p) for p in context["targets.csv"]}
    # Geography is fixed to known/incoming order regions (not country-wide extrapolation).
    regions={p["region"] for p in context["orders.csv"]}|{r.payload["region"].strip() for r in rows if r.file=="orders.csv" and r.payload["region"].strip()}
    for file in ("targets.csv","orders.csv","returns.csv"):
        for r in (x for x in rows if x.file==file):
            p={k:v.strip() for k,v in r.payload.items()}
            errs=[]
            def err(code,field):
                e=(code,field)
                if e not in errs: errs.append(e)
            if file=="targets.csv":
                try:
                    d=iso(p["month_start"])
                    if d.day!=1: err("DQ017","month_start")
                except ValueError: err("DQ017","month_start")
                try:
                    if numeric(p["revenue_target"])<=0 or Decimal(money(p["revenue_target"]))<=0: err("DQ017","revenue_target")
                except (ValueError,InvalidOperation): err("DQ017","revenue_target")
                if p["region"] not in regions: err("DQ017","region")
                if p["source"]!=meta["target_source"]: err("DQ017","source")
                if target_key(p) in targets: err("DQ012","month_start")
                if not errs: targets.add(target_key(p))
            elif file=="orders.csv":
                for k in LINE_FIELDS:
                    if not p[k]: err({"order_id":"DQ002","customer_id":"DQ003"}.get(k,"DQ015"),k)
                if p["sales_line_id"] in ids: err("DQ001","sales_line_id")
                try:
                    q=int(p["quantity"])
                    if not 0<q<=2147483647: err("DQ005","quantity")
                except ValueError: err("DQ005","quantity")
                for k in ("sales","profit"):
                    try:
                        d=numeric(p[k]);money(p[k])
                        if k=="sales" and d<0: err("DQ004",k)
                    except (ValueError,InvalidOperation): err("DQ010",k)
                try:
                    d=numeric(p["discount"])
                    if d>1: err("DQ006","discount")
                    if d<0: err("DQ007","discount")
                except (ValueError,InvalidOperation): err("DQ010","discount")
                ds={}
                for k in ("order_date","ship_date"):
                    try: ds[k]=iso(p[k])
                    except ValueError: err("DQ008",k)
                if len(ds)==2 and ds["ship_date"]<ds["order_date"]:err("DQ009","ship_date")
                if "order_date" in ds and (str(ds["order_date"].replace(day=1)),p["region"]) not in targets:err("DQ014","order_date")
                for k,mapping,fun,code in [("order_id",orders,order_header,"DQ013"),("customer_id",customers,customer,"DQ016"),("product_id",products,product,"DQ016")]:
                    if p[k] in mapping and mapping[p[k]]!=fun(p): err(code,k)
                if not errs:
                    ids.add(p["sales_line_id"]);orders[p["order_id"]]=order_header(p)
                    customers[p["customer_id"]]=customer(p);products[p["product_id"]]=product(p)
            else:
                if not p["order_id"] or p["order_id"] not in orders or p["order_id"] in returns:err("DQ011","order_id")
                if not errs:returns.add(p["order_id"])
            key=(r.file,r.number)
            if errs:
                errors.extend({"source_file":r.file,"source_row_number":r.number,"rule_code":c,"field_name":k,"error_message":RULES[c][1]} for c,k in errs)
            else: accepted[key]=normalize(file,p)
    return accepted,errors

def by_file(accepted):
    return {f:[p for (file,n),p in sorted(accepted.items()) if file==f] for f in FIELDS}

def signature(errors):
    return {(e["source_file"],int(e["source_row_number"]),e["rule_code"],e["field_name"]) for e in errors}
