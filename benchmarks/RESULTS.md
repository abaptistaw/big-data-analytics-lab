# Reproducible results · v0.1.0 portfolio release

## Real local experiment

Two datasets were prepared and benchmarked by the project owner on Windows 10,
Intel i7-4790, 32 GB RAM and HDD storage (hardware reported by owner).
DuckDB 1.5.6, Python 3.13.17, 4 threads, 4 GB configured memory limit per
connection, one warm-up plus three measured repetitions per query/format.
The four original reports are preserved byte-for-byte.

| Dataset | Reports |
|---|---|
| 100,000 lines | [JSON](win10-100000.json) · [CSV](win10-100000.csv) |
| 5,000,000 lines | [JSON](win10-5000000.json) · [CSV](win10-5000000.csv) |

### Correctness

Both scales produced 100 fictional companies, distinct sequential IDs equal
to the row count, zero invalid rows under the configured controls, and
identical ordered query results across all three curated representations
according to the report. All 100,000-line SQL result digests and controls
also matched the earlier independent SQLite generator contract check
([generator-smoke.json](generator-smoke.json)). No real customer data is used.

### File sizes (MiB)

| Scale | Raw CSV (separate) | Curated CSV | Parquet Zstd | DuckDB native |
|---|---:|---:|---:|---:|
| 100,000 | 5.84 | 8.18 | 2.26 | 2.51 |
| 5,000,000 | 300.81 | 418.17 | 111.24 | 212.76 |

Raw CSV is an ETL input, not one of the three equivalent curated representations.
At the full scale, Parquet used 73.40% less space than curated CSV; the
native database used 49.12% less. This is specific to this generated data.

### Median SQL execution plus fetchall (ms)

| 100K query | CSV | Parquet | DuckDB |
|---|---:|---:|---:|
| Global KPIs | 62.889 | 18.212 | 2.863 |
| Monthly | 79.232 | 17.447 | 10.825 |
| Category/channel | 66.418 | 12.268 | 7.383 |
| Company/month | 77.939 | 9.317 | 3.562 |
| Top companies | 57.807 | 7.965 | 3.084 |

| 5M query | CSV | Parquet | DuckDB |
|---|---:|---:|---:|
| Global KPIs | 1133.294 | 202.357 | 27.324 |
| Monthly | 1321.371 | 217.084 | 135.399 |
| Category/channel | 1389.900 | 166.716 | 74.295 |
| Company/month | 1296.306 | 116.915 | 17.496 |
| Top companies | 1146.025 | 102.940 | 22.088 |

Native DuckDB was faster in each of these measured queries; on the 5M
company/month query its median was 74.09× faster than scanning the curated CSV.
This is a **matched storage-format experiment using the same SQL engine**,
not an engine competition or a cold-disk benchmark.

### Pipeline and total benchmark durations

| Scale | Sum of measured preparation phases | Benchmark wall time | Max observed process RSS (MiB) |
|---|---:|---:|---:|
| 100K | 1.91 s | 1.95 s | 68.81 |
| 5M | 55.02 s | 29.97 s | 215.86 |

Preparation includes raw generation, transform, exports and validation.
Wall time includes connection setup, warm-ups and the 45 measured samples.
RSS is sampled process resident memory including all open connections,
cache and Python overhead, not isolated per-query allocation. OS cache is
uncontrolled. No broader workload or production scalability claim follows.

## Packaging checks

The original generator check generated 100,000 rows and independently
exercised the five query contracts in SQLite. The development environment
did not have DuckDB or Streamlit available and could not install DuckDB.
Two real target-PC benchmarks and the original dashboard screenshot were
subsequently supplied. They demonstrate the ETL and benchmark pipeline
executed successfully and the sales dashboard displayed matching indicators.
The separate installer test output was not supplied.

The portfolio snapshot adds two evidence tests that recalculate the consistency
of the four saved reports and compare the 100K query hashes to SQLite.
The source computation and benchmark engine are unchanged. UI corrections
(grouped category chart, units in millions, bundled reports usable without
prepared data) have been source-compiled but not runtime-tested in the
packaging environment. The GitHub workflow is configured but not yet run.

Portfolio evidence verification: Python 3.12 ran 19 tests (15 passed, 4
DuckDB integration tests skipped); Python 3.13 ran 19 tests (14 passed,
5 skipped including the psutil sampler). Both added evidence checks passed
on both versions. The full integration suite still requires installation
of DuckDB/psutil and confirmation of CI.
