"""Canonical data contract; no PostgreSQL dependency."""
import csv, json, hashlib
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data" / "generated" / "demo"
LINE_FIELDS = "sales_line_id order_id order_date ship_date ship_mode customer_id customer_name segment product_id source_product_id product_name category subcategory country region state city quantity sales profit discount".split()
RETURN_FIELDS = ["order_id"]
TARGET_FIELDS = ["month_start", "region", "revenue_target", "source"]
CENT = Decimal("0.01")

def key(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:32]

def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def read_csv(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != fields:
            raise ValueError(f"{path.name}: expected columns {fields}, got {reader.fieldnames}")
        for i, r in enumerate(reader, 2):
            if None in r or any(v is None or not v.strip() for v in r.values()):
                raise ValueError(f"{path.name}:{i}: missing or extra field")
            yield {k: v.strip() for k, v in r.items()}

def amount(value):
    d = Decimal(str(value))
    if not d.is_finite() or abs(d) >= Decimal("10000000000000000"):
        raise ValueError(f"Invalid amount: {value}")
    return d.quantize(CENT)

def put_unique(mapping, k, value, label):
    if k in mapping and mapping[k] != value:
        raise ValueError(f"Conflicting {label}: {k}")
    mapping[k] = value

def add_date(dates, d):
    dates[d] = (d, d.year, (d.month - 1)//3 + 1, d.month, d.replace(day=1))

def read_dataset(folder):
    meta = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    if meta.get("currency") != "USD" or not meta.get("source") or not meta.get("target_source"):
        raise ValueError("Expected USD, source and target_source in metadata.json")
    customers, products, locations, dates, orders, lines, returns, targets = {}, {}, {}, {}, {}, {}, {}, {}
    region_set = set()
    for r in read_csv(folder/"orders.csv", LINE_FIELDS):
        try:
            od, sd = date.fromisoformat(r["order_date"]), date.fromisoformat(r["ship_date"])
            qty = int(r["quantity"]); sales = amount(r["sales"]); profit = amount(r["profit"])
            raw_discount = Decimal(r["discount"])
            if not raw_discount.is_finite() or not 0 <= raw_discount <= 1:
                raise ValueError("Discount must be between 0 and 1")
            discount = raw_discount.quantize(Decimal("0.000001"))
            if qty <= 0 or qty > 2147483647 or sales < 0 or sd < od:
                raise ValueError("Invalid quantity, sales, or dates")
        except (ValueError, InvalidOperation) as exc:
            raise ValueError(f"Invalid line {r['sales_line_id']}: {exc}") from exc
        cid, pid, oid, lid, sid = r["customer_id"], r["product_id"], r["order_id"], key(r["country"],r["region"],r["state"],r["city"]), r["sales_line_id"]
        if sid in lines: raise ValueError(f"Duplicate line ID: {sid}")
        put_unique(customers,cid,(cid,r["customer_name"],r["segment"]),"customer")
        put_unique(products,pid,(pid,r["source_product_id"],r["product_name"],r["category"],r["subcategory"]),"product")
        put_unique(locations,lid,(lid,r["country"],r["region"],r["state"],r["city"]),"location")
        put_unique(orders,oid,(oid,cid,lid,od,sd,r["ship_mode"]),"order")
        add_date(dates,od); add_date(dates,sd); region_set.add(r["region"])
        lines[sid]=(sid,oid,pid,qty,sales,profit,discount)
    if not lines: raise ValueError("No sales lines")
    for r in read_csv(folder/"returns.csv",RETURN_FIELDS):
        oid=r["order_id"]
        if oid not in orders or oid in returns: raise ValueError(f"Unknown or duplicate return: {oid}")
        returns[oid]=(oid,)
    for r in read_csv(folder/"targets.csv",TARGET_FIELDS):
        d=date.fromisoformat(r["month_start"]); region=r["region"]; target=amount(r["revenue_target"]); k=(d,region)
        if d.day != 1 or region not in region_set or target<=0 or k in targets or r["source"]!=meta["target_source"]:
            raise ValueError(f"Invalid or duplicate target: {k}")
        targets[k]=(d,region,target,r["source"])
    actual_keys = {(v[3].replace(day=1),locations[v[2]][2]) for v in orders.values()}
    if actual_keys - set(targets): raise ValueError("Missing monthly regional targets")
    # Full contiguous daily calendar, including dates without sales.
    d=min(dates); end=max(dates)
    while d<=end: add_date(dates,d); d+=timedelta(days=1)
    return {"dim_customer":customers,"dim_product":products,"dim_location":locations,"dim_date":dates,
            "fact_orders":orders,"fact_sales":lines,"fact_returns":returns,"fact_targets":targets}, meta

def metrics(tables):
    lines=tables["fact_sales"].values()
    return {"lines":len(tables["fact_sales"]),"orders":len(tables["fact_orders"]),
            "returns":len(tables["fact_returns"]),"targets":len(tables["fact_targets"]),
            "revenue":sum((r[4] for r in lines),Decimal("0.00")),
            "profit":sum((r[5] for r in lines),Decimal("0.00"))}
