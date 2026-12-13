import csv
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from sales_lab.generator import generate_csv,iter_sales,derive,validate_rows,RAW_SCHEMA,SCHEMA
from sales_lab.queries import QUERIES,canonical_digest,round_order,FORMATS
from sales_lab.engine import sql_string,csv_relation,validate_settings
from sales_lab.pipeline import atomic_json,data_folder,load_manifest,FILES
from sales_lab.benchmark import summarize,RSSSampler,save_csv

class GeneratorTests(unittest.TestCase):
    def test_determinism_and_unique_ids(self):
        x=list(iter_sales(500))
        self.assertEqual(x,list(iter_sales(500)))
        self.assertNotEqual(x,list(iter_sales(500,123)))
        self.assertEqual([r[0] for r in x],list(range(1,501)))

    def test_all_companies(self):
        self.assertEqual({r[2] for r in iter_sales(100)},set(range(1,101)))

    def test_money_integer_floor(self):
        row=(1,"2025-01-01",1,"La Paz","Food","Online",3,101,99,1500)
        self.assertEqual(derive(row),(303,257,297,-40))

    def test_raw_file_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"raw.csv"
            controls=generate_csv(p,1000)
            with p.open(newline="",encoding="utf-8") as f:
                reader=csv.reader(f)
                self.assertEqual(next(reader),[k for k,_ in RAW_SCHEMA])
                rows=list(reader)
            self.assertEqual(len(rows),1000)
            self.assertEqual(controls["companies"],100)
            self.assertEqual(controls["rows"],1000)
            self.assertEqual(controls["revenue_cents"]-controls["cost_cents"],controls["profit_cents"])
            self.assertGreater(controls["negative_sales"],0)
            with self.assertRaises(FileExistsError):
                generate_csv(p,1)

    def test_independent_sqlite_analytics(self):
        """SQL query shape tested using SQLite; this is not a DuckDB benchmark."""
        with tempfile.TemporaryDirectory() as tmp:
            control=generate_csv(Path(tmp)/"raw.csv",2500)
        db=sqlite3.connect(":memory:")
        try:
            columns=", ".join(f"{k} {'TEXT' if t in ('DATE','VARCHAR') else 'INTEGER'}" for k,t in SCHEMA)
            db.execute(f"CREATE TABLE sales_data ({columns})")
            placeholders=",".join("?" for _ in SCHEMA)
            db.executemany(f"INSERT INTO sales_data VALUES ({placeholders})",(r+derive(r) for r in iter_sales(2500)))
            kpi=db.execute(QUERIES["kpis"]).fetchone()
            self.assertEqual(kpi,(control["rows"],control["quantity"],control["gross_cents"],
                                  control["revenue_cents"],control["cost_cents"],control["profit_cents"],
                                  control["negative_sales"]))
            for name,sql in QUERIES.items():
                rows=db.execute(sql).fetchall()
                self.assertEqual(canonical_digest(rows),canonical_digest(db.execute(sql).fetchall()),name)
                self.assertLessEqual(len(rows),30)
        finally: db.close()

class ContractTests(unittest.TestCase):
    def test_reject_invalid_limits(self):
        for n in (0,-1,10_000_001,True,1.5):
            with self.assertRaises(ValueError): validate_rows(n)
        for args in ((0,4),(4,17),(17,4),(True,1)):
            with self.assertRaises(ValueError): validate_settings(*args)

    def test_sql_escaped_paths(self):
        self.assertEqual(sql_string("O'Brien"),"'O''Brien'")
        relation=csv_relation("user's path.csv")
        self.assertIn("user''s path.csv",relation)
        self.assertIn("'sale_date': 'DATE'",relation)
        self.assertIn("'profit_cents': 'BIGINT'",relation)

    def test_balanced_order(self):
        self.assertEqual(round_order(FORMATS,0,0),FORMATS)
        self.assertEqual({round_order(FORMATS,0,r)[0] for r in range(3)},set(FORMATS))

    def test_digest(self):
        self.assertEqual(canonical_digest([(1,"a")]),canonical_digest([[1,"a"]]))
        self.assertNotEqual(canonical_digest([(1,"a")]),canonical_digest([(2,"a")]))

    def test_summarize(self):
        samples=[{"elapsed_ms":v,"rss_peak_sampled_bytes":100+v,"rss_delta_sampled_bytes":v} for v in (9,1,5)]
        out=summarize(samples)
        self.assertEqual((out["median_ms"],out["min_ms"],out["max_ms"]),(5,1,9))
        self.assertEqual(out["max_sampled_rss_bytes"],109)

    def test_manifest_size_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=data_folder(tmp,100)
            folder.mkdir()
            files={}
            for key,name in FILES.items():
                (folder/name).write_bytes(b"abc")
                files[key]={"name":name,"bytes":3}
            d={"schema_version":1,"synthetic_data":True,"files":files}
            atomic_json(folder/"manifest.json",d)
            self.assertEqual(load_manifest(folder),d)
            (folder/"sales.csv").write_bytes(b"changed")
            with self.assertRaises(ValueError): load_manifest(folder)

    def test_csv_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"report.csv"
            save_csv(p,[{"method":"csv","rows":123}])
            with p.open(encoding="utf-8",newline="") as f:
                self.assertEqual(list(csv.DictReader(f)),[{"method":"csv","rows":"123"}])

    @unittest.skipUnless(importlib.util.find_spec("psutil"),"psutil unavailable")
    def test_rss_sample(self):
        with RSSSampler() as r:
            x=bytearray(1000000)
            self.assertEqual(len(x),1000000)
        self.assertGreater(r.initial,0)
        self.assertGreaterEqual(r.peak,r.initial)

if __name__=="__main__": unittest.main()
