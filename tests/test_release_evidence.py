"""Audit committed measurements without manufacturing new performance numbers."""
import csv
import json
from pathlib import Path
import statistics
import unittest
from sales_lab.queries import QUERIES, FORMATS

ROOT=Path(__file__).resolve().parents[1]/"benchmarks"

class ReleaseEvidenceTests(unittest.TestCase):
    def test_real_reports(self):
        for n in (100000,5000000):
            with self.subTest(rows=n):
                prefix=ROOT/f"win10-{n}"
                d=json.loads(prefix.with_suffix(".json").read_text(encoding="utf-8"))
                self.assertEqual(d["rows"],n)
                self.assertTrue(d["all_equal"])
                self.assertEqual(d["controls"]["distinct_ids"],n)
                self.assertEqual(d["controls"]["invalid_rows"],0)
                self.assertEqual(d["controls"]["companies"],100)
                self.assertEqual(set(d["results"]),set(QUERIES))
                with prefix.with_suffix(".csv").open(encoding="utf-8",newline="") as f:
                    rows=list(csv.DictReader(f))
                self.assertEqual(len(rows),15)
                self.assertEqual(len({(r["query"],r["format"]) for r in rows}),15)
                for row in rows:
                    q=d["results"][row["query"]]
                    self.assertTrue(q["equal_outputs"])
                    self.assertEqual(row["equal_outputs"],"True")
                    self.assertEqual(row["result_sha256"],q["result_sha256"])
                    self.assertEqual(int(row["result_rows"]),q["result_rows"])
                    self.assertEqual(set(q["formats"]),set(FORMATS))
                    s=q["formats"][row["format"]]
                    self.assertEqual(len(s["samples"]),d["repeats"])
                    self.assertEqual(s["median_ms"],statistics.median(x["elapsed_ms"] for x in s["samples"]))
                    self.assertEqual(float(row["median_ms"]),round(s["median_ms"],3))

    def test_independent_100k_contract(self):
        ref=json.loads((ROOT/"generator-smoke.json").read_text(encoding="utf-8"))
        actual=json.loads((ROOT/"win10-100000.json").read_text(encoding="utf-8"))
        self.assertEqual(ref["controls"],actual["controls"])
        for k,v in ref["query_contracts"].items():
            self.assertEqual(actual["results"][k]["result_sha256"],v["sha256"])

if __name__=="__main__": unittest.main()
