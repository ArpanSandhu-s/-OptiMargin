"""Convert Tableau's standard US Sample Superstore workbook to canonical CSVs.
This is an optional source adapter; sample workbook revisions can differ.
"""
import argparse,json,random
from pathlib import Path
from datetime import datetime,date
from .model import ROOT,LINE_FIELDS,RETURN_FIELDS,TARGET_FIELDS,key,amount,write_csv,read_dataset,metrics

def sheets(path):
    if path.suffix.lower()==".xlsx":
        from openpyxl import load_workbook
        workbook=load_workbook(path,read_only=True,data_only=True)
        result={}
        try:
            for s in workbook:
                rows=s.iter_rows(values_only=True); header=next(rows,())
                if not header: continue
                result[s.title.strip().lower()]=[dict(zip([str(x).strip() for x in header],r)) for r in rows if any(x is not None for x in r)]
        finally: workbook.close()
        return result
    if path.suffix.lower()==".xls":
        import xlrd
        wb=xlrd.open_workbook(path)
        result={}
        for s in wb.sheets():
            if not s.nrows: continue
            hdr=[str(x).strip() for x in s.row_values(0)]; records=[]
            for i in range(1,s.nrows):
                record={}
                for j,k in enumerate(hdr):
                    cell=s.cell(i,j)
                    record[k]=xlrd.xldate_as_datetime(cell.value,wb.datemode) if cell.ctype==xlrd.XL_CELL_DATE else cell.value
                if any(v not in ("",None) for v in record.values()): records.append(record)
            result[s.name.strip().lower()]=records
        return result
    raise ValueError("Use a .xlsx or .xls workbook")

def value(r,*keys):
    for k in keys:
        if k in r and r[k] is not None and str(r[k]).strip():
            v=r[k]
            return str(int(v)) if isinstance(v,float) and v.is_integer() else str(v).strip()
    raise ValueError("Missing nonempty field: "+str(keys))

def as_date(r,k):
    v=r.get(k)
    if isinstance(v,datetime): return v.date()
    if isinstance(v,date): return v
    try: return date.fromisoformat(str(v))
    except ValueError: return datetime.strptime(str(v),"%m/%d/%Y").date()

def convert(path,folder):
    data=sheets(path)
    if "orders" not in data or "returns" not in data:
        raise ValueError("Expected workbook with Orders and Returns sheets; use the US Sample Superstore version.")
    rows=[]; keys=set()
    for r in data["orders"]:
        od,sd=as_date(r,"Order Date"),as_date(r,"Ship Date")
        country=value(r,"Country","Country/Region")
        if country.lower() not in ("united states","united states of america","usa","us"):
            raise ValueError("Use the US USD sample, not a global version with ambiguous currencies.")
        pid,pname,cat,sub=(value(r,k) for k in ("Product ID","Product Name","Category","Sub-Category"))
        # Preserve source ID but disambiguate reused product IDs with catalogue attributes.
        product_key=key(pid,pname,cat,sub); region=value(r,"Region"); keys.add((od.replace(day=1),region))
        rows.append(dict(zip(LINE_FIELDS,[value(r,"Row ID"),value(r,"Order ID"),od,sd,value(r,"Ship Mode"),value(r,"Customer ID"),value(r,"Customer Name"),value(r,"Segment"),product_key,pid,pname,cat,sub,"United States",region,value(r,"State"),value(r,"City"),value(r,"Quantity"),amount(value(r,"Sales")),amount(value(r,"Profit")),value(r,"Discount")])))
    returns=[{"order_id":value(r,"Order ID")} for r in data["returns"] if value(r,"Returned").lower() in ("yes","true","1")]
    # Hypothetical targets, NOT supplied by Tableau. Fixed seeded planning values.
    rng=random.Random(2026)
    targets=[dict(month_start=d,region=r,revenue_target=rng.randrange(15000,35001,500),source="synthetic_plan") for d,r in sorted(keys)]
    write_csv(folder/"orders.csv",LINE_FIELDS,rows);write_csv(folder/"returns.csv",RETURN_FIELDS,returns);write_csv(folder/"targets.csv",TARGET_FIELDS,targets)
    (folder/"metadata.json").write_text(json.dumps({"source":"tableau_sample_superstore_us","currency":"USD","target_source":"synthetic_plan","source_filename":path.name,"description":"Tableau fictional sample orders/returns, source sales and profit rounded to cents; hypothetical targets are generated separately."},indent=2),encoding="utf-8")
    print(metrics(read_dataset(folder)[0]))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("workbook",type=Path);p.add_argument("--data",type=Path,default=ROOT/"data"/"generated"/"superstore")
    a=p.parse_args();convert(a.workbook,a.data)
