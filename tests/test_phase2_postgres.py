"""Explicit opt-in: this suite requires a freshly created disposable PostgreSQL database.
Never point OM_PHASE2_TEST_DSN at your real project database."""
import os,unittest,shutil,tempfile
from pathlib import Path
from decimal import Decimal

@unittest.skipUnless(os.environ.get("OM_PHASE2_TEST_DSN"),"requires disposable OM_PHASE2_TEST_DSN")
class PostgresIntegration(unittest.TestCase):
    def test_full_lifecycle(self):
        import psycopg
        from scripts.db import connect
        from scripts.init_db import main as init_phase1
        from scripts.load_warehouse import load
        from scripts.model import DEFAULT_DATA
        from scripts.phase2.fixtures import generate
        from scripts.phase2.pipeline import initialize,run,assert_baseline,table_rows,view_metrics,LAB,BASE
        old=os.environ.get("OPTIMARGIN_DSN");os.environ["OPTIMARGIN_DSN"]=os.environ["OM_PHASE2_TEST_DSN"]
        try:
            with connect() as conn,conn.cursor() as cur:
                cur.execute("SELECT nspname FROM pg_namespace WHERE nspname IN ('optimargin','optimargin_lab','om_etl','om_staging')")
                self.assertFalse(cur.fetchall(),"Test DB must be empty of all project schemas")
            init_phase1();load(DEFAULT_DATA)
            with tempfile.TemporaryDirectory() as tmp:
                root=generate(DEFAULT_DATA,Path(tmp)/"fixtures")
                initialize();initialize()
                clean=run(root/"clean_baseline");bad=run(root/"corrupted_batch");missing=run(root/"missing_target")
                self.assertEqual((clean["accepted"],bad["accepted"],bad["rejected"],bad["errors"],missing["rejected"]),(9951,9951,17,18,1))
                with connect() as conn,conn.cursor() as cur:
                    assert_baseline(cur)
                    before=table_rows(cur,LAB)
                    cur.execute("SELECT COUNT(*) FROM om_etl.quarantine WHERE batch_id=%s",(bad["batch_id"],))
                    self.assertEqual(cur.fetchone()[0],17)
                inc=run(root/"incremental_batch","incremental")
                self.assertEqual(inc["status"],"COMPLETED")
                replay=run(root/"incremental_batch","incremental");self.assertTrue(replay["replay"]);self.assertEqual(replay["batch_id"],inc["batch_id"])
                # Change byte hash while keeping keys identical: rejected, not silently duplicated.
                altered=root/"duplicate_keys";shutil.copytree(root/"incremental_batch",altered)
                with (altered/"metadata.json").open("a",encoding="utf8") as f:f.write("\n")
                reject=run(altered,"incremental");self.assertEqual((reject["status"],reject["rejected"]),("REJECTED",13))
                with connect() as conn,conn.cursor() as cur:
                    after=table_rows(cur,LAB);assert_baseline(cur)
                    m=view_metrics(cur,LAB)
                    self.assertEqual(m,dict(lines=9588,orders=4812,returns=280,targets=96,revenue=Decimal("5656939.35"),profit=Decimal("1073305.37")))
                    self.assertEqual(len(after["fact_sales"])-len(before["fact_sales"]),12)
                with self.assertRaisesRegex(RuntimeError,"INTENTIONAL ROLLBACK"):run(root/"rollback_batch","incremental",fail_after_sales=True)
                with connect() as conn,conn.cursor() as cur:
                    assert_baseline(cur);self.assertEqual(table_rows(cur,LAB),after)
                    cur.execute("SELECT batch_id FROM om_etl.batch_runs WHERE status='FAILED' AND source_name='rollback_batch'");failed=cur.fetchone()[0]
                    cur.execute("SELECT COUNT(*) FROM om_staging.raw_records WHERE batch_id=%s",(failed,));self.assertEqual(cur.fetchone()[0],0)
                    cur.execute("SELECT COUNT(*) FROM om_etl.reconciliation WHERE NOT passed");self.assertEqual(cur.fetchone()[0],0)
                retry=run(root/"rollback_batch","incremental");self.assertEqual(retry["status"],"COMPLETED")
                with connect() as conn,conn.cursor() as cur:
                    assert_baseline(cur);self.assertEqual(view_metrics(cur,LAB)["lines"],9600)
                    cur.execute("SELECT COUNT(*) FROM om_etl.batch_runs WHERE mode='incremental' AND status='COMPLETED'");self.assertEqual(cur.fetchone()[0],2)
                from scripts.phase2.reconcile import report
                report(inc["batch_id"])
        finally:
            if old is None:os.environ.pop("OPTIMARGIN_DSN",None)
            else:os.environ["OPTIMARGIN_DSN"]=old
