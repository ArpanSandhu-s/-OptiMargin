import json, tempfile, unittest, shutil
from pathlib import Path
from decimal import Decimal
from scripts.model import DEFAULT_DATA
from scripts.phase2.fixtures import generate
from scripts.phase2.validator import FIELDS,read_batch,validate,signature,by_file,batch_hash
from scripts.phase2.contract import export_batch,compare_native

class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.out=Path(cls.tmp.name)/"fixtures";generate(DEFAULT_DATA,cls.out)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def result(self,name,context=None):
        path=self.out/name;rows,meta=read_batch(path)
        a,e=validate(rows,meta,context)
        self.assertEqual(signature(e),signature(json.loads((path/"expected_errors.json").read_text())))
        self.assertEqual(len(rows),len(a)+len({(x["source_file"],x["source_row_number"]) for x in e}))
        return a,e
    def test_clean_exact(self):
        a,e=self.result("clean_baseline");self.assertEqual((len(a),len(e)),(9951,0))
        orders=by_file(a)["orders.csv"]
        self.assertEqual(sum(Decimal(p["sales"]) for p in orders),Decimal("5655739.35"))
        self.assertEqual(sum(Decimal(p["profit"]) for p in orders),Decimal("1073090.37"))
    def test_corruption_exact_manifest(self):
        clean,_=self.result("clean_baseline");a,e=self.result("corrupted_batch")
        self.assertEqual(a,clean);self.assertEqual(len(e),18);self.assertEqual(len({(x["source_file"],x["source_row_number"]) for x in e}),17)
        self.assertTrue(any(Decimal(p["profit"])<0 for p in by_file(a)["orders.csv"]))
    def test_missing_target(self):
        a,e=self.result("missing_target");self.assertEqual((len(a),len(e)),(0,1))
    def test_incremental_context(self):
        clean,_=self.result("clean_baseline");a,e=self.result("incremental_batch",by_file(clean))
        self.assertEqual((len(a),len(e)),(13,0))
        self.assertEqual(sum(Decimal(p["profit"]) for p in by_file(a)["orders.csv"]),Decimal("215.00"))
    def test_repeat_keys_rejected(self):
        clean,_=self.result("clean_baseline");a,_=self.result("incremental_batch",by_file(clean))
        context={f:by_file(clean)[f]+by_file(a)[f] for f in FIELDS}
        rows,meta=read_batch(self.out/"incremental_batch");a,e=validate(rows,meta,context)
        self.assertFalse(a);self.assertEqual(len(e),13)
    def test_reproducible(self):
        other=Path(self.tmp.name)/"other";generate(DEFAULT_DATA,other)
        for p in self.out.iterdir():self.assertEqual(batch_hash(p),batch_hash(other/p.name))
    def test_contract_parity_and_tamper(self):
        folder=self.out/"corrupted_batch";output=Path(self.tmp.name)/"contract";export_batch(folder,output)
        a,e=self.result("corrupted_batch");compare_native(output/"reference",a,e)
        # Deliberately altered exported output; no actual Designer execution.
        shutil.copytree(output/"reference",output/"tampered")
        path=output/"tampered"/"accepted_orders.csv";path.write_text(path.read_text().replace("DEMO-000001","ALTERED",1))
        with self.assertRaisesRegex(ValueError,"mismatch"):compare_native(output/"tampered",a,e)
    def test_incremental_contract_exports_context(self):
        clean,_=self.result("clean_baseline");context=by_file(clean)
        folder=self.out/"incremental_batch";output=Path(self.tmp.name)/"incremental-contract"
        export_batch(folder,output,context)
        self.assertTrue((output/"context"/"orders.csv").exists())
        a,e=self.result("incremental_batch",context)
        compare_native(output/"reference",a,e)
