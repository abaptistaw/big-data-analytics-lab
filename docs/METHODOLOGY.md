# Experimental methodology

## Data generation and ETL

The generator uses a fixed Python PRNG seed (20261213), a sequential sale line
ID, and a streaming CSV writer. The first 100 records guarantee representation
of all 100 fictional companies whenever the dataset has at least 100 records;
the rest have randomized activity. Region is determined by company ID; product
category, date, channel, quantity, unit price/cost and discount are simulated.
This is not a statistically realistic sample of Bolivia's economy.

Raw monetary inputs are integer simulated BOB cents; discount is in basis
points (100 basis points = 1 percentage point). For each positive-valued line:

- gross = quantity × unit price cents
- revenue = floor(gross × (10000 − discount basis points) / 10000)
- cost = quantity × unit cost cents
- profit = revenue − cost

Floored discounts are an explicit lab convention, not a recommendation for
commercial accounting. Profit excludes all other business expenses. The
generator computes independent control totals while writing. DuckDB reads raw
CSV with explicit types, calculates the same fields independently with SQL
integer arithmetic, materializes the native table, exports curated CSV and
Zstandard Parquet (row group size target 122880) and validates all formats
with counts and precise aggregate controls including distinct IDs and invalid
row checks. A completed manifest means all those controls agreed at build
time. The manifest checks file sizes on subsequent reads; it is not a
cryptographic integrity system, and a same-sized change might escape that
check. VERIFY reruns the complete controls.

The three analytical files contain the same curated schema: 10 raw columns
plus 4 derived columns. Raw CSV is separately kept as ETL evidence and excluded
from the curated storage comparison. Files are ignored in Git.

## Metrics

- File size: bytes on disk after close/checkpoint, not filesystem allocated
  blocks or cumulative memory. MiB = 1048576 bytes. The raw CSV is separate.
- Preparation seconds: raw generation, DuckDB transformation/checkpoint,
  export for each format and validated control phase; not benchmark timings.
- Query seconds: high-resolution monotonic clock around execute and fetchall.
  Every format uses the same DuckDB version, thread and memory settings.
  Open three connections, warm up each query/format once, then rotate the
  starting format by query and repetition. No operating-system cache
  clearing, no claim of cold disk throughput. Every result is small and
  explicitly ordered; compare SHA-256 of the canonical result tuples.
- Median, minimum and maximum per query and format from each measured round.
  No averages across unrelated SQL queries are marketed as universal speedup.
- Memory: process resident set size via psutil, sampled every 20 ms plus
  before/after endpoints. Short spikes can be missed; all open connections,
  Python overhead and retained caches contribute. The DuckDB configured
  memory limit is not a hard cap on total process memory. The repeated
  connection design deliberately avoids labeling this isolated query memory.

There are five fixed queries, each executed with the same inputs and SQL
over each of the three curated representations. A mismatch raises an error,
rather than recording a new successful report. Reports record scale, seed,
engine version, Python version, platform, logical CPUs, RAM, settings,
preparation timing, size, controls and per-query samples.

## Known limitations

No production benchmark, distributed execution, cold-cache comparison,
external audit, multi-user load, data ingestion from real systems, or
exact per-query allocator accounting. Results from the target PC should not
be generalized to other workloads. The initial packaging environment only
ran generator and SQL contract checks with SQLite, not DuckDB. Actual
DuckDB integration and UI testing must take place where dependencies can be
installed. The SQLite contract test explicitly does not compare file formats
or timing.

## Implementation references

- DuckDB SQL COPY and Parquet writer: https://duckdb.org/docs/stable/sql/statements/copy
- Parquet overview: https://duckdb.org/docs/stable/data/parquet/overview
- Numeric operations (integer division): https://duckdb.org/docs/current/sql/functions/numeric
- DuckDB configuration: https://duckdb.org/docs/stable/configuration/overview
- File format considerations: https://duckdb.org/docs/stable/guides/performance/file_formats
