"""DuckDB SQL engine configuration and typed storage views."""
from pathlib import Path
from contextlib import contextmanager
from .generator import RAW_SCHEMA,SCHEMA

def duckdb_module():
    try:
        import duckdb
        return duckdb
    except ImportError as exc:
        raise RuntimeError("DuckDB is required. Run INSTALL.ps1 or pip install -e .") from exc

def sql_string(value):
    # User paths are never interpreted as arbitrary SQL.
    return "'" + str(value).replace("'","''") + "'"

def validate_settings(threads,memory_gb):
    if not isinstance(threads,int) or isinstance(threads,bool) or not 1<=threads<=16:
        raise ValueError("Threads must be 1 to 16")
    if not isinstance(memory_gb,int) or isinstance(memory_gb,bool) or not 1<=memory_gb<=16:
        raise ValueError("Memory limit must be 1 to 16 GB")
    return threads,memory_gb

def configure(conn,threads,memory_gb):
    validate_settings(threads,memory_gb)
    conn.execute(f"SET threads={threads}")
    conn.execute(f"SET memory_limit='{memory_gb}GB'")
    conn.execute("SET enable_progress_bar=false")

def csv_relation(path,schema=SCHEMA):
    cols="{"+", ".join(sql_string(k)+": "+sql_string(t) for k,t in schema)+"}"
    return f"read_csv({sql_string(Path(path).resolve().as_posix())}, auto_detect=false, header=true, delim=',', columns={cols}, dateformat='%Y-%m-%d')"

def raw_relation(path):
    return csv_relation(path,RAW_SCHEMA)

def create_sales(conn,raw):
    conn.execute(f"""CREATE TABLE sales AS
        WITH gross AS (
            SELECT *, CAST(quantity AS BIGINT)*unit_price_cents AS gross_cents
            FROM {raw_relation(raw)}
        ), net AS (
            SELECT *, (gross_cents*(10000-discount_bps)) // 10000 AS revenue_cents,
            CAST(quantity AS BIGINT)*unit_cost_cents AS cost_cents FROM gross
        )
        SELECT *, revenue_cents-cost_cents AS profit_cents FROM net""")

@contextmanager
def connect_format(folder,fmt,threads=4,memory_gb=4):
    folder=Path(folder).resolve()
    duckdb=duckdb_module()
    paths={"csv":folder/"sales.csv","parquet":folder/"sales.parquet","duckdb":folder/"sales.duckdb"}
    if fmt not in paths:
        raise ValueError("Unknown format")
    if not paths[fmt].is_file():
        raise ValueError(f"Missing data file: {paths[fmt].name}")
    conn=duckdb.connect(str(paths[fmt]),read_only=True) if fmt=="duckdb" else duckdb.connect(":memory:")
    try:
        configure(conn,threads,memory_gb)
        if fmt=="csv": rel=csv_relation(paths[fmt])
        elif fmt=="parquet": rel=f"read_parquet({sql_string(paths[fmt].as_posix())})"
        else: rel="sales"
        conn.execute(f"CREATE TEMP VIEW sales_data AS SELECT * FROM {rel}")
        yield conn
    finally:
        conn.close()

CONTROL_SQL="""SELECT COUNT(*) AS "rows", COUNT(DISTINCT sale_id) AS distinct_ids,
    MIN(sale_id) AS min_id, MAX(sale_id) AS max_id, COUNT(DISTINCT company_id) AS companies,
    SUM(quantity) AS quantity, SUM(gross_cents) AS gross_cents, SUM(revenue_cents) AS revenue_cents,
    SUM(cost_cents) AS cost_cents, SUM(profit_cents) AS profit_cents,
    SUM(CASE WHEN profit_cents<0 THEN 1 ELSE 0 END) AS negative_sales,
    CAST(MIN(sale_date) AS VARCHAR) AS first_date, CAST(MAX(sale_date) AS VARCHAR) AS last_date,
    SUM(CASE WHEN sale_id IS NULL OR company_id IS NULL OR company_id NOT BETWEEN 1 AND 100
        OR sale_date IS NULL OR sale_date<'2025-01-01' OR sale_date>'2025-12-31'
        OR region IS NULL OR category IS NULL OR channel IS NULL
        OR quantity IS NULL OR quantity NOT BETWEEN 1 AND 12
        OR unit_price_cents IS NULL OR unit_price_cents<=0
        OR unit_cost_cents IS NULL OR unit_cost_cents<0 OR unit_cost_cents>unit_price_cents
        OR discount_bps IS NULL OR discount_bps NOT BETWEEN 0 AND 3000
        OR gross_cents IS NULL OR revenue_cents IS NULL OR cost_cents IS NULL OR profit_cents IS NULL
        OR gross_cents<>quantity*unit_price_cents OR cost_cents<>quantity*unit_cost_cents
        OR revenue_cents<>(gross_cents*(10000-discount_bps)) // 10000
        OR profit_cents<>revenue_cents-cost_cents
        THEN 1 ELSE 0 END) AS invalid_rows
    FROM sales_data"""

def controls(conn):
    cursor=conn.execute(CONTROL_SQL)
    columns=[d[0] for d in cursor.description]
    return dict(zip(columns,cursor.fetchone()))
