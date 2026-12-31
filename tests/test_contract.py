import tempfile,unittest
from pathlib import Path
from decimal import Decimal
from scripts.generate_demo import generate
from scripts.model import read_dataset,metrics,read_csv,write_csv,LINE_FIELDS,RETURN_FIELDS,TARGET_FIELDS

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.folder=Path(self.temp.name)
        generate(self.folder,240,42)
    def tearDown(self): self.temp.cleanup()
    def test_generated_data(self):
        tables,meta=read_dataset(self.folder);m=metrics(tables)
        self.assertEqual(m["orders"],240);self.assertTrue(240<=m["lines"]<=720)
        self.assertEqual(meta["source"],"synthetic_demo")
        self.assertGreater(m["revenue"],Decimal(0))
    def test_duplicate_line(self):
        path=self.folder/"orders.csv";rows=list(read_csv(path,LINE_FIELDS));rows.append(rows[0])
        write_csv(path,LINE_FIELDS,rows)
        with self.assertRaisesRegex(ValueError,"Duplicate line"):read_dataset(self.folder)
    def test_unknown_return(self):
        path=self.folder/"returns.csv";rows=list(read_csv(path,RETURN_FIELDS));rows.append({"order_id":"NONEXISTENT"})
        write_csv(path,RETURN_FIELDS,rows)
        with self.assertRaisesRegex(ValueError,"Unknown or duplicate return"):read_dataset(self.folder)
    def test_invalid_discount(self):
        path=self.folder/"orders.csv";rows=list(read_csv(path,LINE_FIELDS));rows[0]["discount"]="1.1"
        write_csv(path,LINE_FIELDS,rows)
        with self.assertRaisesRegex(ValueError,"Discount must"):read_dataset(self.folder)
    def test_conflicting_header(self):
        path=self.folder/"orders.csv";rows=list(read_csv(path,LINE_FIELDS))
        duplicate=dict(rows[0],sales_line_id="new",ship_mode="Conflicting")
        rows.append(duplicate);write_csv(path,LINE_FIELDS,rows)
        with self.assertRaisesRegex(ValueError,"Conflicting order"):read_dataset(self.folder)
    def test_missing_target(self):
        path=self.folder/"targets.csv";rows=list(read_csv(path,TARGET_FIELDS))
        write_csv(path,TARGET_FIELDS,[])
        with self.assertRaisesRegex(ValueError,"Missing monthly"):read_dataset(self.folder)
