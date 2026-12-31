"""Read-only localhost smoke check for the running OptiMargin API."""
import argparse
import json
import math
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BATCH = "be9f505b-3e75-4390-b117-47a53463b007"
BASE = dict(sales_lines=9576, orders=4800, customers=600, products=60,
            units_sold=28968, revenue=5655739.35, profit=1073090.37,
            profit_margin_pct=18.97, aov=1178.28, returned_orders=279,
            return_rate_pct=5.81)

def check(condition, message):
    if not condition:
        raise ValueError(message)

def close(a, b):
    return math.isclose(a, b, rel_tol=0, abs_tol=0.011)

def run(base, batch):
    failures = []
    def request(path, params=None, body=None):
        url = base.rstrip("/") + path
        if params:
            url += "?" + urlencode(params)
        data = None if body is None else json.dumps(body).encode()
        req = Request(url, data=data, headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=20) as res:
            return json.load(res)
    def get(path, **params):
        return request("/api/v1/" + path, params)
    def test(name, fn):
        try:
            fn()
            print("PASS | " + name)
        except Exception as exc:
            failures.append(name)
            print(f"FAIL | {name}: {exc}")
    def health():
        v = request("/health")
        check(v["status"] == "ok" and v["database"] == "connected" and v["phase3_views"], "Unhealthy service")
    def kpis():
        v = get("kpis")
        check(all(close(v[k], x) for k, x in BASE.items()), "Baseline mismatch")
    def filtered():
        v = get("kpis", region="Central")
        check(v["orders"] == 1203 and close(v["revenue"], 1438171.25) and close(v["profit"], 278670.81), "Central mismatch")
        v = get("monthly", start_date="2024-01-01", end_date="2024-01-31")
        check(len(v) == 1 and close(v[0]["revenue"], 262240.90), "January mismatch")
    def aggregate(path, count):
        rows = get(path, **({"limit":1000} if path in ("products","customers") else {}))
        check(len(rows) == count, f"{path} count: {len(rows)}")
        check(close(sum(r["revenue"] for r in rows), BASE["revenue"]), "Revenue mismatch")
        if path == "targets":
            check(close(sum(r["revenue_target"] for r in rows), 4765580), "Target mismatch")
            check(close(sum(r["variance"] for r in rows), 890159.35), "Variance mismatch")
    def audit():
        rows = get("data-quality", batch_id=batch)
        check(len(rows) == 1, "Expected exactly one audit row")
        r = rows[0]
        check((r["status"],r["input_rows"],r["accepted_rows"],r["rejected_rows"],r["violations"]) == ("COMPLETED",9968,9951,17,18), "Audit counts mismatch")
        check(close(r["acceptance_rate_pct"], 99.83), "Acceptance rate mismatch")
        rules = get("rule-failures", batch_id=batch)
        check(sum(x["violations"] for x in rules) == 18 and len({x["rule_code"] for x in rules}) == 16, "Rule counts mismatch")
    def options():
        r = get("filter-options")
        check(set(r["regions"]) == {"Central","East","South","West"}, "Regions mismatch")
        check(r["min_date"] == "2024-01-01" and r["max_date"] == "2025-12-31", "Date range mismatch")
    def paging():
        first = get("products", limit=5)
        next_ = get("products", limit=5, offset=5)
        check(len(first) == len(next_) == 5 and not ({r["product_id"] for r in first} & {r["product_id"] for r in next_}), "Pagination mismatch")
    def simulator():
        for amount in (0, 10):
            r = request("/api/v1/simulate-discount", body={"reduction_pct": amount})
            expected = 84829.07 if amount else 0
            check(close(r["incremental_profit"], expected), "Scenario uplift mismatch")
            check(close(r["projected_margin_pct"], 20.17 if amount else 18.97), "Scenario margin mismatch")
    def strict():
        try:
            get("kpis", unexpected="1")
        except HTTPError as e:
            check(e.code == 422, "Wrong invalid-query status")
        else:
            raise ValueError("Unexpected query accepted")
    checks = [("Health",health),("Baseline KPIs",kpis),("Region/date filters",filtered),("Filter options",options)]
    checks.extend((f"{p} reconciliation",lambda p=p,n=n: aggregate(p,n)) for p,n in [("monthly",24),("regions",4),("products",60),("customers",600),("discounts",4),("targets",96)])
    checks.extend([("Audit and rule failures",audit),("Pagination",paging),("Discount scenario",simulator),("Strict query validation",strict)])
    for name, fn in checks:
        test(name,fn)
    print(f"FINAL API SMOKE: {len(checks)-len(failures)}/{len(checks)} passed")
    return int(bool(failures))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--batch-id", default=BATCH)
    args = parser.parse_args()
    url = urlsplit(args.base_url)
    if url.scheme != "http" or url.hostname not in ("127.0.0.1","localhost","::1") or url.username or url.password or url.query or url.fragment or url.path not in ("","/"):
        parser.error("Use a local HTTP service URL only")
    sys.exit(run(args.base_url, args.batch_id))
