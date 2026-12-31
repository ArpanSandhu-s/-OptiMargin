"""Opt-in, read-only checks against your existing synthetic OptiMargin warehouse."""
import os
import unittest
from fastapi.testclient import TestClient
from backend.main import app
from decimal import Decimal

BATCH="be9f505b-3e75-4390-b117-47a53463b007"
EXPECTED=dict(sales_lines=9576,orders=4800,customers=600,products=60,units_sold=28968,
              revenue=5655739.35,profit=1073090.37,profit_margin_pct=18.97,aov=1178.28,
              returned_orders=279,return_rate_pct=5.81)

@unittest.skipUnless(os.getenv("OM_API_LIVE")=="1","Set OM_API_LIVE=1 to test your running PostgreSQL warehouse")
class LiveTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
    def tearDown(self):
        self.client.close()
    def get(self,path,**params):
        r=self.client.get(path,params=params)
        self.assertEqual(r.status_code,200,f"{path}: {r.text}")
        return r.json()
    def test_health_and_baseline(self):
        self.assertTrue(self.get("/health")["phase3_views"],"Phase 3 executive view missing")
        self.assertEqual(self.get("/api/v1/kpis"),EXPECTED)
        from scripts.db import connect
        from psycopg.rows import dict_row
        with connect() as conn:
            conn.read_only=True
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute("SELECT * FROM optimargin_analytics.v_executive_kpis")
                row = cur.fetchone()
                for key, value in EXPECTED.items():
                    col = "average_order_value" if key == "aov" else key
                    self.assertAlmostEqual(float(row[col]), value, places=2, msg=key)
               
    def test_all_analytics(self):
        for path,count in [("monthly",24),("regions",4),("products",60),("customers",600),("discounts",4),("targets",96)]:
            rows=self.get("/api/v1/"+path,**({"limit":1000} if path in ("products","customers") else {}))
            self.assertEqual(len(rows),count,path)
            self.assertAlmostEqual(sum(x["revenue"] for x in rows),EXPECTED["revenue"],places=2,msg=path)
        t=self.get("/api/v1/targets")
        self.assertAlmostEqual(sum(r["revenue_target"] for r in t),4765580,places=2)
        self.assertAlmostEqual(sum(r["variance"] for r in t),890159.35,places=2)
    def test_filter_and_paging(self):
        f=self.get("/api/v1/kpis",region="Central")
        self.assertAlmostEqual(f["revenue"],1438171.25,places=2)
        jan=self.get("/api/v1/monthly",start_date="2024-01-01",end_date="2024-01-31")
        self.assertEqual(len(jan),1)
        self.assertAlmostEqual(jan[0]["revenue"],262240.90,places=2)
        p1=self.get("/api/v1/products",limit=5)
        p2=self.get("/api/v1/products",limit=5,offset=5)
        self.assertFalse({x["product_id"] for x in p1}&{x["product_id"] for x in p2})
        opts=self.get("/api/v1/filter-options")
        self.assertEqual(set(opts["regions"]),{"Central","East","South","West"})
    def test_audit_batch(self):
        batch=self.get("/api/v1/data-quality",batch_id=BATCH)
        self.assertEqual(len(batch),1)
        b=batch[0]
        self.assertEqual((b["status"],b["input_rows"],b["accepted_rows"],b["rejected_rows"],b["violations"]),("COMPLETED",9968,9951,17,18))
        rules=self.get("/api/v1/rule-failures",batch_id=BATCH)
        self.assertEqual(sum(r["violations"] for r in rules),18)
        self.assertEqual(len({r["rule_code"] for r in rules}),16)
    def test_scenario(self):
        r=self.client.post("/api/v1/simulate-discount",json={"reduction_pct":10})
        self.assertEqual(r.status_code,200,r.text)
        s=r.json()
        self.assertAlmostEqual(s["base_revenue"],EXPECTED["revenue"],places=2)
        self.assertLessEqual(abs(s["incremental_profit"]-84829.065),0.005001)
        self.assertAlmostEqual(s["projected_margin_pct"],20.17,places=2)
