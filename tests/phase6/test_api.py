"""HTTP contract, query binding and scenario arithmetic (no live DB required)."""
import unittest
from decimal import Decimal
from datetime import date
from fastapi.testclient import TestClient
from backend.main import app
from backend.db import get_reader
from backend import queries as q
from backend.schemas import Filters, TargetFilters

BASE = dict(sales_lines=9576,orders=4800,customers=600,products=60,units_sold=28968,
            revenue=5655739.35,profit=1073090.37,profit_margin_pct=18.97,
            aov=1178.28,returned_orders=279,return_rate_pct=5.81)
SIM = dict(sales_lines=9576,base_revenue=Decimal("5655739.35"),base_profit=Decimal("1073090.37"),
           recovery=Decimal("848290.65"),unsupported_lines=0)

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.calls=[]
        self.rows=[]
        def fake():
            def read(sql,params=()):
                self.calls.append((sql,params))
                return self.rows
            yield read
        app.dependency_overrides[get_reader]=fake
        self.client=TestClient(app)
    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()

    def test_health(self):
        self.rows=[dict(ready=True,phase3_views=True)]
        self.assertEqual(self.client.get("/health").json()["status"],"ok")
        self.rows=[dict(ready=False,phase3_views=False)]
        self.assertEqual(self.client.get("/health").status_code,503)

    def test_kpis(self):
        self.rows=[BASE]
        r=self.client.get("/api/v1/kpis")
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json(),BASE)
        self.assertIn("COUNT(DISTINCT order_id)",self.calls[-1][0])

    def test_filter_binding(self):
        self.rows=[BASE]
        attack="West' OR 1=1 --"
        r=self.client.get("/api/v1/kpis",params={"region":attack,"start_date":"2024-01-01","end_date":"2024-12-31"})
        self.assertEqual(r.status_code,200)
        sql,params=self.calls[-1]
        self.assertNotIn(attack,sql)
        self.assertEqual(params,(date(2024,1,1),date(2024,12,31),attack))

    def test_list_routes_and_pagination(self):
        for path in ("monthly","regions","products","customers","discounts","targets","data-quality","rule-failures"):
            r=self.client.get("/api/v1/"+path)
            self.assertEqual((r.status_code,r.json()),(200,[]),path)
        r=self.client.get("/api/v1/products",params={"region":"East","limit":2,"offset":3})
        self.assertEqual(r.status_code,200)
        self.assertEqual(self.calls[-1][1],("East",2,3))
        self.assertEqual(self.client.get("/api/v1/customers?limit=1001").status_code,422)

    def test_validation(self):
        for path in ("monthly?start_date=2025-01-01&end_date=2024-01-01",
                     "targets?start_month=2024-01-02","targets?category=Furniture",
                     "data-quality?batch_id=abc","kpis?start_date=nonsense","products?offset=-1"):
            self.assertEqual(self.client.get("/api/v1/"+path).status_code,422,path)
        self.assertEqual(self.client.post("/api/v1/simulate-discount",json={"reduction_pct":-1}).status_code,422)
        self.assertEqual(self.client.post("/api/v1/simulate-discount",json={"reduction_pct":101}).status_code,422)

    def test_simulation(self):
        self.rows=[SIM]
        for pct,expected in [(0,0),(10,84829.07),(100,848290.65)]:
            r=self.client.post("/api/v1/simulate-discount",json={"reduction_pct":pct})
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.json()["incremental_profit"],expected)
        self.rows=[dict(SIM,unsupported_lines=1)]
        self.assertEqual(self.client.post("/api/v1/simulate-discount",json={"reduction_pct":10}).status_code,422)

    def test_empty_simulation(self):
        self.rows=[dict(sales_lines=0,base_revenue=0,base_profit=0,recovery=0,unsupported_lines=0)]
        r=self.client.post("/api/v1/simulate-discount",json={"reduction_pct":10})
        self.assertEqual(r.status_code,200)
        self.assertIsNone(r.json()["projected_margin_pct"])

    def test_target_grain(self):
        sql,params=q.targets(TargetFilters(region="West",start_month=date(2024,1,1)))
        self.assertIn("optimargin.v_monthly_region",sql)
        self.assertEqual(params,(date(2024,1,1),"West"))

    def test_options_schema(self):
        self.rows=[dict(regions=["West"],categories=["Furniture"],segments=["Consumer"],min_date=date(2024,1,1),max_date=date(2025,12,31))]
        self.assertEqual(self.client.get("/api/v1/filter-options").json()["regions"],["West"])

    def test_openapi(self):
        self.assertEqual(len(self.client.get("/openapi.json").json()["paths"]),12)
