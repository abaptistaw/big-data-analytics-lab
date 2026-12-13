"""Stage raw CSV, transform with DuckDB, export three equivalent representations."""
from datetime import datetime,timezone
from pathlib import Path
import json
import shutil
import tempfile
from time import perf_counter
from . import __version__
from .generator import generate_csv,validate_rows,SEED
from .engine import duckdb_module,configure,create_sales,connect_format,controls,sql_string,validate_settings
from .queries import FORMATS

FILES={"raw":"sales_raw.csv","csv":"sales.csv","parquet":"sales.parquet","duckdb":"sales.duckdb"}
def atomic_json(path,data):
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=p.parent,prefix=p.name+".",suffix=".tmp",delete=False) as f:
        tmp=Path(f.name)
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
    try:
        tmp.replace(p)
    finally:
        tmp.unlink(missing_ok=True)

def data_folder(root,rows):
    return Path(root).resolve()/f"sales-{validate_rows(rows)}"

def load_manifest(folder):
    folder=Path(folder)
    p=folder/"manifest.json"
    if not p.is_file():
        raise ValueError("Prepared dataset not found. Run PREPARE.ps1 first.")
    d=json.loads(p.read_text(encoding="utf-8"))
    if d.get("schema_version")!=1 or not d.get("synthetic_data"):
        raise ValueError("Unknown dataset manifest")
    for k,name in FILES.items():
        file=folder/name
        if not file.is_file() or file.stat().st_size!=d["files"][k]["bytes"]:
            raise ValueError(f"File missing or size changed: {name}. Prepare a fresh dataset.")
    return d

def prepare(root,rows,seed=SEED,threads=4,memory_gb=4,progress=print):
    validate_rows(rows)
    validate_settings(threads,memory_gb)
    duckdb=duckdb_module() # fail before creating data if missing
    root=Path(root).resolve()
    root.mkdir(parents=True,exist_ok=True)
    final=data_folder(root,rows)
    if final.exists():
        raise FileExistsError(f"{final} already exists; no overwrite. Use an unused row count or move the folder.")
    required=rows*700+256*1024**2
    if shutil.disk_usage(root).free<required:
        raise OSError(f"Not enough estimated free disk space: {required/1024**3:.2f} GiB required")
    staged=Path(tempfile.mkdtemp(prefix=f".partial-{rows}-",dir=root))
    times={}
    try:
        progress(f"Generating {rows:,} synthetic lines...")
        start=perf_counter()
        expected=generate_csv(staged/FILES["raw"],rows,seed,lambda a,b:progress(f"Raw CSV: {a:,}/{b:,}"))
        times["generate_raw_seconds"]=perf_counter()-start
        progress("Transforming raw CSV into typed DuckDB table...")
        start=perf_counter()
        conn=duckdb.connect(str(staged/FILES["duckdb"]))
        try:
            configure(conn,threads,memory_gb)
            create_sales(conn,staged/FILES["raw"])
            conn.execute("CHECKPOINT")
            times["transform_duckdb_seconds"]=perf_counter()-start
            progress("Exporting equivalent CSV and Zstandard Parquet...")
            for fmt,options in [("csv","FORMAT CSV, HEADER true"),("parquet","FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 122880")]:
                start=perf_counter()
                target=sql_string((staged/FILES[fmt]).as_posix())
                conn.execute(f"COPY sales TO {target} ({options})")
                times[f"export_{fmt}_seconds"]=perf_counter()-start
        finally:
            conn.close()
        progress("Validating each format against independent generator totals...")
        start=perf_counter()
        validated={}
        for fmt in FORMATS:
            with connect_format(staged,fmt,threads,memory_gb) as connection:
                actual=controls(connection)
            if actual!=expected:
                raise ValueError(f"Integrity failure in {fmt}: expected {expected}, got {actual}")
            validated[fmt]=actual
            progress(f"{fmt}: {actual['rows']:,} rows and exact financial controls verified")
        times["validation_seconds"]=perf_counter()-start
        info={"schema_version":1,"lab_version":__version__,"created_utc":datetime.now(timezone.utc).isoformat(),
              "synthetic_data":True,"currency":"BOB simulated; monetary amounts in integer cents",
              "rows":rows,"seed":seed,"duckdb_version":duckdb.__version__,
              "threads":threads,"memory_gb":memory_gb,"controls":expected,
              "validated_controls":validated,"phases":times,
              "files":{k:{"name":n,"bytes":(staged/n).stat().st_size} for k,n in FILES.items()}}
        atomic_json(staged/"manifest.json", info)
        if final.exists():
            raise FileExistsError("Destination appeared during preparation; refusing overwrite")
        staged.rename(final)
        return final,info
    except BaseException:
        # A failed preparation is never mistaken for a valid dataset.
        # Keep the partial folder for inspection rather than removing user data.
        progress(f"Incomplete build retained at {staged}")
        raise
