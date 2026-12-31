import tempfile,unittest
from pathlib import Path
from datetime import date
from scripts.prepare_superstore import convert
from scripts.model import read_dataset, metrics

class SuperstoreAdapterTests(unittest.TestCase):
    def test_xlsx_fixture(self):
        from openpyxl import Workbook
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); book=Workbook(); orders=book.active; orders.title="Orders"
            orders.append(["Row ID","Order ID","Order Date","Ship Date","Ship Mode","Customer ID","Customer Name","Segment","Country/Region","City","State","Region","Product ID","Category","Sub-Category","Product Name","Sales","Quantity","Discount","Profit"])
            orders.append([1,"O1",date(2024,1,1),date(2024,1,4),"Standard Class","C1","Sample Customer","Consumer","United States","Seattle","Washington","West","P1","Furniture","Chairs","Chair A",170.15,2,0.1,20.23])
            orders.append([2,"O1",date(2024,1,1),date(2024,1,4),"Standard Class","C1","Sample Customer","Consumer","United States","Seattle","Washington","West","P1","Furniture","Chairs","Chair B",101.15,1,0.2,-5.0])
            returns=book.create_sheet("Returns");returns.append(["Returned","Order ID"]);returns.append(["Yes","O1"])
            path=root/"fixture.xlsx";book.save(path)
            convert(path,root/"out");tables,meta=read_dataset(root/"out");m=metrics(tables)
            self.assertEqual((m["lines"],m["orders"],m["returns"],m["targets"]),(2,1,1,1))
            self.assertEqual(len(tables["dim_product"]),2)
            self.assertEqual(meta["source"],"tableau_sample_superstore_us")
