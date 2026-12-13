# Big Data Analytics Lab

**Reproducible local analytics over millions of synthetic sale lines.**

A portfolio-sized data engineering experiment: generate a deterministic raw CSV, transform it into a typed DuckDB table, export equivalent CSV and Zstandard Parquet datasets, then compare storage size, execution time and observed process memory using identical SQL queries.

[Documentación en español](README.es.md) · [Methodology](docs/METHODOLOGY.md) · [Verification status](benchmarks/RESULTS.md)

![Measured query latency and storage comparison on five million synthetic rows](docs/assets/storage-benchmark.png)

## Real results at a glance

The project owner's Windows 10 PC (i7-4790, 32 GB RAM, HDD; hardware reported by owner) processed **5,000,000 synthetic sale lines** across 100 fictional companies, with zero invalid rows under the configured controls and identical SQL outputs across formats.

| Representation | Curated size | Company/month query median |
|---|---:|---:|
| CSV | 418.17 MiB | 1296.306 ms |
| Zstd Parquet | 111.24 MiB | 116.915 ms |
| DuckDB native | 212.76 MiB | 17.496 ms |

**73.40% smaller** Parquet than the curated CSV; **74.09×** native DuckDB vs CSV on the selective company/month query. The measured sum of preparation phases was 55.02 s and the complete benchmark wall time was 29.97 s. The 100K independent SQLite query hashes match the real DuckDB report.

[5M real report](benchmarks/win10-5000000.json) · [5M detail CSV](benchmarks/win10-5000000.csv) · [100K report](benchmarks/win10-100000.json) · [Full results and caveats](benchmarks/RESULTS.md)

These are synthetic, single-machine measurements using one engine and repeated/warm cache conditions, not cold-disk or distributed performance. They do not establish production performance.

## Overview

```mermaid
flowchart LR
    A[Streaming synthetic generator] --> B[Raw CSV]
    A --> C[Independent integer controls]
    B --> D[DuckDB ETL]
    D --> E[Curated CSV]
    D --> F[Zstd Parquet]
    D --> G[DuckDB table]
    C --> H[Exact validation]
    E --> H
    F --> H
    G --> H
    H --> I[Matched SQL benchmark]
    I --> J[JSON / CSV evidence]
    G --> K[Streamlit analytics]
```

- Default target: **5,000,000** fictional sales lines, 100 fictitious companies, nine Bolivian departments, eight product categories, three sales channels and a fixed synthetic 2025 date range.
- Streaming Python generation avoids holding millions of records in Python memory.
- Integer cents and basis points preserve deterministic monetary rounding; simulated BOB, not real accounting.
- The DuckDB transformation creates three equivalent curated representations. Raw CSV is kept separately as an ETL input.
- All formats must match independently computed row counts, quantities, gross/net amounts, cost, profit and negative-sale counts before the dataset is marked prepared.
- Five analytical queries use the same SQL engine and return small, exactly comparable result sets. Timing, file size and process RSS are recorded separately.
- Local bilingual Streamlit dashboard and portable JSON/CSV reports. No external inference, no API keys, no GPU requirement.

## Quick start (Windows)

Use Python 3.13. From the project directory review the scripts, then:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\INSTALL.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\PREPARE.ps1 -Rows 100000
powershell -NoProfile -ExecutionPolicy Bypass -File .\BENCHMARK.ps1 -Rows 100000
```

The installation uses a project-specific virtual environment; it does not
modify global Python, Ollama, other projects, or GPU drivers. It downloads free
Python packages if necessary. A full DuckDB runtime is required for the
integration tests; without it the real format tests are explicitly skipped.

After the smoke run succeeds, generate the full dataset:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\PREPARE.ps1 -Rows 5000000
powershell -NoProfile -ExecutionPolicy Bypass -File .\BENCHMARK.ps1 -Rows 5000000
```

Defaults: 4 DuckDB threads, 4 GB memory limit per configured connection, 3
measured repetitions per query/format plus one warm-up each. These are
configurable with `-Threads`, `-MemoryGB`, and `-Repeats` (benchmark only).
Preparation checks for an estimated 3.5 GiB of free disk space at the full scale
before it starts; actual space and time depend on the data and system. **The
dataset is generated locally and not distributed.** Never run preparation on
real customer data. Existing completed folders are never overwritten.
An interrupted preparation leaves a clearly named partial directory.

The two scales are separate:

```text
data/sales-100000/
data/sales-5000000/
  sales_raw.csv
  sales.csv
  sales.parquet
  sales.duckdb
  manifest.json
benchmarks/
  local-100000.json
  local-100000.csv
  local-5000000.json
  local-5000000.csv
```

Data and local reports are ignored by Git. Rerunning the benchmark reuses
the prepared dataset and replaces the local report for that scale.
To revalidate a completed dataset without overwriting it, use
`VERIFY.ps1 -Rows 5000000` through the same PowerShell invocation pattern.

Open the dashboard to inspect the bundled real reports immediately, or explore sales after preparing a local dataset:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\RUN.ps1
```

The app runs on loopback (normally http://127.0.0.1:8501); stop with Ctrl+C.
It queries only the native DuckDB file through read-only connections and
parameterized company filters. It does not expose arbitrary SQL.

## Cross-platform CLI

```bash
python -m venv .venv
# Activate the virtual environment for your shell.
python -m pip install -e ".[demo]"
python -m unittest discover -s tests -v
python -m sales_lab.cli prepare --rows 100000
python -m sales_lab.cli benchmark --rows 100000
python -m sales_lab.cli verify --rows 100000
python -m streamlit run app.py
```

The full default is 5 million if `--rows` is omitted. Preparation and benchmark
commands accept `--data`, `--threads`, and `--memory-gb`; benchmark supports
`--repeats` and `--output`. Use the same data root and row count.
`--seed` is accepted only by preparation; each folder represents one seed.
No PySpark cluster, model, or additional database server is required.

## Benchmark design

| Query | Business operation |
|---|---|
| kpis | Count, quantity and integer monetary sums |
| monthly | Twelve-month sales / contribution trend |
| category_channel | Group by product category and sales channel |
| company_month | Selective company 42 + July date range |
| top_companies | Top ten fictional companies by gross profit |

Measure statement execution + fetchall using persistent connections and a
warm/repeated-cache protocol, not isolated cold-cache disk throughput.
The leading format rotates across repetitions and queries. Inspect the JSON
for every sample; the CSV has 15 summary rows. If any results differ, stop
without recording a new successful benchmark. Hashes are computed over the
ordered result rows, not just totals.

**Interpretation:** all three representations use DuckDB; this is a comparison
of local data representations, not three database engines. Sampled process RSS
includes retained buffers and all open connections. It is not an exact isolated
query memory profile. No scale-out throughput or production performance claims.

## Verification status (v0.1.0)

Real 100K and 5M results were supplied by the project owner and are preserved in
the repository. The original sales dashboard was visually checked on Windows.
The public snapshot corrects the additive revenue/profit chart and exposes
the included benchmark reports without generating any data. The updated UI
is source-compiled but not runtime-tested here. The packaging environment
lacks DuckDB; the four integration tests are provided, but the local
installer log has not been supplied. GitHub CI is configured, not yet run.
Evidence consistency tests verify the reports without pretending to rerun
the actual benchmark.

## License and scope

MIT for our source. Third-party software is independently licensed; see
[third-party notes](docs/THIRD_PARTY.md). This is a synthetic single-node
analytics experiment, not a production accounting, ETL or fraud detection
system. It does not contain real sales, customers, personal records or
commercial source code. No distributed Big Data capability is claimed.
