"""Reproducible, clearly synthetic sample; no network or database required."""
import argparse, json, random
from datetime import date,timedelta
from decimal import Decimal
from .model import DEFAULT_DATA, LINE_FIELDS, RETURN_FIELDS, TARGET_FIELDS, write_csv, amount, read_dataset, metrics

def generate(folder, n_orders=4800, seed=42):
    rng=random.Random(seed)
    locations=[("West","California","Los Angeles"),("West","Washington","Seattle"),("East","New York","New York City"),("East","Massachusetts","Boston"),("Central","Illinois","Chicago"),("Central","Texas","Dallas"),("South","Florida","Miami"),("South","Georgia","Atlanta")]
    groups=[("Furniture","Chairs",200),("Furniture","Tables",450),("Office Supplies","Paper",25),("Office Supplies","Binders",45),("Technology","Phones",350),("Technology","Accessories",80)]
    products=[(f"P{i:03}",f"{sub} Model {j+1}",cat,sub,Decimal(base+j*7)) for i,(cat,sub,base,j) in enumerate(((*g,j) for g in groups for j in range(10)),1)]
    customers=[(f"C{i:04}",f"Demo Customer {i:04}",rng.choice(["Consumer","Corporate","Home Office"])) for i in range(1,601)]
    start=date(2024,1,1); rows=[]; returns=[]; line=0
    for i in range(1,n_orders+1):
        oid=f"DEMO-{i:06}"; od=start+timedelta(days=rng.randrange(731))
        shipmode=rng.choice(["Standard Class","Second Class","First Class"])
        sd=od+timedelta(days=rng.randint(3,7) if shipmode=="Standard Class" else rng.randint(1,3))
        region,state,city=rng.choice(locations); cid,name,segment=rng.choice(customers)
        if rng.random() < (0.09 if region=="South" else 0.045): returns.append({"order_id":oid})
        for _ in range(rng.randint(1,3)):
            pid,pname,category,sub,price=rng.choice(products); qty=rng.randint(1,5); line+=1
            discount=Decimal(rng.choice(["0","0.05","0.10","0.15","0.20","0.30","0.40"] if category=="Furniture" else ["0","0","0.05","0.10","0.15","0.20"]))
            cost_ratio=Decimal("0.77") if category=="Furniture" else Decimal("0.63")
            revenue=amount(price*qty*(1-discount)); cost=amount(price*qty*cost_ratio)
            rows.append(dict(zip(LINE_FIELDS,[str(line),oid,od,sd,shipmode,cid,name,segment,pid,pid,pname,category,sub,"United States",region,state,city,qty,revenue,revenue-cost,discount])))
    target_rng=random.Random(seed+1); targets=[]
    for yr in (2024,2025):
        for month in range(1,13):
            for region in sorted({r["region"] for r in rows}):
                plan=Decimal(target_rng.randrange(38000,58001,500))*(Decimal("1.08") if yr==2025 else 1)
                targets.append(dict(month_start=date(yr,month,1), region=region,revenue_target=amount(plan),source="synthetic_plan"))
    write_csv(folder/"orders.csv",LINE_FIELDS,rows); write_csv(folder/"returns.csv",RETURN_FIELDS,returns); write_csv(folder/"targets.csv",TARGET_FIELDS,targets)
    (folder/"metadata.json").write_text(json.dumps({"source":"synthetic_demo","currency":"USD","target_source":"synthetic_plan","seed":seed,"description":"Generated fictional transactions; not real company data."},indent=2),encoding="utf-8")
    print(metrics(read_dataset(folder)[0]))

if __name__=="__main__":
    from pathlib import Path
    p=argparse.ArgumentParser(); p.add_argument("--data",type=Path,default=DEFAULT_DATA); p.add_argument("--orders",type=int,default=4800); p.add_argument("--seed",type=int,default=42)
    args=p.parse_args()
    if args.orders<1: p.error("--orders must be positive")
    generate(args.data,args.orders,args.seed)
