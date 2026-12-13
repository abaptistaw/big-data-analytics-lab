"""Actual integration tests. Run after INSTALL.ps1; no mock database engine."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from sales_lab.pipeline import prepare,load_manifest
from sales_lab.engine import connect_format,controls
from sales_lab.benchmark import run_benchmark
from sales_lab.queries import QUERIES,FORMATS

@unittest.skipUnless(importlib.util.find_spec("duckdb") and importlib.util.find_spec("psutil"),"Real DuckDB/psutil not installed")
class DuckDBIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.folder,cls.manifest=prepare(cls.tmp.name,2000,threads=2,memory_gb=1,progress=lambda _:None)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_prepare_and_format_controls(self):
        self.assertEqual(load_manifest(self.folder),self.manifest)
        self.assertEqual(self.manifest["rows"],2000)
        self.assertEqual(self.manifest["controls"]["companies"],100)
        for fmt in FORMATS:
            with connect_format(self.folder,fmt,2,1) as c:
                self.assertEqual(controls(c),self.manifest["controls"])

    def test_all_queries_equal_and_report(self):
        out=Path(self.tmp.name)/"benchmark"
        report=run_benchmark(self.folder,out,repeats=2,threads=2,memory_gb=1,progress=lambda _:None)
        self.assertTrue(report["all_equal"])
        self.assertEqual(len(report["results"]),len(QUERIES))
        self.assertEqual(json.loads(out.with_suffix(".json").read_text()),report)
        for q in report["results"].values():
            self.assertTrue(q["equal_outputs"])
            self.assertEqual(set(q["formats"]),set(FORMATS))
            self.assertTrue(all(len(v["samples"])==2 for v in q["formats"].values()))
        with out.with_suffix(".csv").open(encoding="utf-8",newline="") as f:
            self.assertEqual(len(list(csv.DictReader(f))),15)

    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            prepare(self.tmp.name,2000,threads=2,memory_gb=1,progress=lambda _:None)

    def test_read_only_native(self):
        with connect_format(self.folder,"duckdb",2,1) as c:
            with self.assertRaises(Exception):
                c.execute("DELETE FROM sales")
            self.assertEqual(c.execute("SELECT COUNT(*) FROM sales_data").fetchone()[0],2000)

if __name__=="__main__": unittest.main()
