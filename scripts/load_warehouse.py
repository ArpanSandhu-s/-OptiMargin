"""Validated full snapshot load. No incremental/Alteryx processing in Phase 1."""
import argparse
from pathlib import Path
from .model import DEFAULT_DATA, read_dataset, metrics
from .db import connect

# Fixed internal identifiers only. Bind all data values through COPY.
COLUMNS = {
    "dim_customer":"customer_id,customer_name,segment",
    "dim_product":"product_id,source_product_id,product_name,category,subcategory",
    "dim_location":"location_id,country,region,state,city",
    "dim_date":"date_id,year,quarter,month,month_start",
    "fact_orders":"order_id,customer_id,location_id,order_date,ship_date,ship_mode",
    "fact_sales":"sales_line_id,order_id,product_id,quantity,sales,profit,discount",
    "fact_returns":"order_id",
    "fact_targets":"month_start,region,revenue_target,source"
}

def load(folder, replace=False):
    tables,meta=read_dataset(folder)
    qualified=", ".join("optimargin."+name for name in COLUMNS)+", optimargin.dataset_metadata"
    with connect() as conn:
        with conn.cursor() as cur:
            # Prevent overlapping snapshot loads and readers seeing a partial dataset.
            cur.execute("LOCK TABLE "+qualified+" IN ACCESS EXCLUSIVE MODE")
            occupied=False
            for name in (*COLUMNS,"dataset_metadata"):
                cur.execute("SELECT EXISTS (SELECT 1 FROM optimargin."+name+")")
                occupied |= cur.fetchone()[0]
            if occupied and not replace:
                raise RuntimeError("Warehouse already has a snapshot. Use --replace ONLY if you intend to replace all OptiMargin data.")
            if occupied:
                cur.execute("TRUNCATE "+qualified)
            for name,columns in COLUMNS.items():
                with cur.copy(f"COPY optimargin.{name} ({columns}) FROM STDIN") as cp:
                    for row in tables[name].values(): cp.write_row(row)
                print(f"Staged {name}: {len(tables[name]):,}")
            cur.execute("INSERT INTO optimargin.dataset_metadata(source,target_source,currency) VALUES (%s,%s,%s)",
                (meta["source"],meta["target_source"],meta["currency"]))
    print("PASS: Snapshot committed atomically.")
    print(metrics(tables))

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--data",type=Path,default=DEFAULT_DATA); p.add_argument("--replace",action="store_true")
    args=p.parse_args(); load(args.data,args.replace)
