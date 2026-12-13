"""Matched SQL, exact output equivalence, rotating order and process RSS sampling."""
from contextlib import ExitStack
from datetime import datetime,timezone
from pathlib import Path
import csv
import platform
import statistics
import tempfile
import threading
from time import perf_counter

from . import __version__
from .engine import connect_format,duckdb_module,validate_settings
from .pipeline import load_manifest,atomic_json
from .queries import QUERIES,FORMATS,canonical_digest,round_order

class RSSSampler:
    """Observed in-process RSS, not a precise per-query allocation measurement."""
    def __init__(self,interval=.02):
        import psutil
        self.process=psutil.Process()
        self.interval=interval
        self.stop=threading.Event()
        self.initial=0
        self.peak=0
        self.thread=None
    def sample(self):
        self.peak=max(self.peak,self.process.memory_info().rss)
    def poll(self):
        while not self.stop.wait(self.interval):
            self.sample()
    def __enter__(self):
        self.initial=self.process.memory_info().rss
        self.peak=self.initial
        self.thread=threading.Thread(target=self.poll,daemon=True)
        self.thread.start()
        return self
    def __exit__(self,*args):
        self.stop.set()
        self.thread.join()
        self.sample()

def measure(conn,sql):
    with RSSSampler() as rss:
        start=perf_counter()
        rows=conn.execute(sql).fetchall()
        ms=(perf_counter()-start)*1000
    return rows,{"elapsed_ms":ms,"rss_start_bytes":rss.initial,"rss_peak_sampled_bytes":rss.peak,
                 "rss_delta_sampled_bytes":max(0,rss.peak-rss.initial)}

def summarize(samples):
    elapsed=[x["elapsed_ms"] for x in samples]
    return {"median_ms":statistics.median(elapsed),"min_ms":min(elapsed),"max_ms":max(elapsed),
            "max_sampled_rss_bytes":max(x["rss_peak_sampled_bytes"] for x in samples),
            "max_sampled_delta_bytes":max(x["rss_delta_sampled_bytes"] for x in samples),
            "samples":samples}

def save_csv(path,rows):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",newline="",dir=path.parent,suffix=".tmp",delete=False) as f:
        tmp=Path(f.name)
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def run_benchmark(folder,output,repeats=3,threads=4,memory_gb=4,progress=print):
    validate_settings(threads,memory_gb)
    if isinstance(repeats,bool) or not isinstance(repeats,int) or not 1<=repeats<=10:
        raise ValueError("Repeats must be 1 to 10")
    d=load_manifest(folder)
    duckdb=duckdb_module()
    import psutil
    prefix=Path(output)
    start=perf_counter()
    results={}
    details=[]
    with ExitStack() as stack:
        connections={fmt:stack.enter_context(connect_format(folder,fmt,threads,memory_gb)) for fmt in FORMATS}
        for index,(name,sql) in enumerate(QUERIES.items()):
            progress(f"Query: {name}")
            gold=None
            # One warm-up per format for each query; excluded from measurements.
            for fmt in round_order(FORMATS,index,0):
                rows=connections[fmt].execute(sql).fetchall()
                digest=canonical_digest(rows)
                if gold is None: gold=digest
                if gold!=digest: raise ValueError(f"Output mismatch during warm-up: {name}/{fmt}")
            samples={fmt:[] for fmt in FORMATS}
            for i in range(repeats):
                for fmt in round_order(FORMATS,index,i):
                    rows,sample=measure(connections[fmt],sql)
                    if canonical_digest(rows)!=gold:
                        raise ValueError(f"Output mismatch: {name}/{fmt}/round {i+1}")
                    sample["round"]=i+1
                    samples[fmt].append(sample)
            results[name]={"result_rows":len(rows),"result_sha256":gold,"equal_outputs":True,
                           "formats":{fmt:summarize(samples[fmt]) for fmt in FORMATS}}
            for fmt in FORMATS:
                s=results[name]["formats"][fmt]
                details.append({"query":name,"format":fmt,"result_rows":len(rows),"result_sha256":gold,
                                "equal_outputs":True,"median_ms":round(s["median_ms"],3),
                                "min_ms":round(s["min_ms"],3),"max_ms":round(s["max_ms"],3),
                                "max_sampled_rss_mib":round(s["max_sampled_rss_bytes"]/1024**2,2),
                                "max_sampled_delta_mib":round(s["max_sampled_delta_bytes"]/1024**2,2)})
                progress(f"  {fmt}: median {s['median_ms']:.2f} ms")
    report={"lab_version":__version__,"created_utc":datetime.now(timezone.utc).isoformat(),"synthetic_data":True,
            "rows":d["rows"],"seed":d["seed"],"duckdb_version":duckdb.__version__,
            "python":platform.python_version(),"system":platform.system(),"cpu_arch":platform.machine(),
            "logical_cpus":psutil.cpu_count(),"ram_bytes":psutil.virtual_memory().total,
            "threads":threads,"memory_gb":memory_gb,"repeats":repeats,"warmups_per_query_format":1,
            "timing_note":"Execute + fetchall; persistent connections; warm/repeated cache; rotating format order; excludes warm-ups.",
            "rss_note":"Sampled process RSS at 20 ms plus endpoints; retained buffers and all process connections included; not precise per-query memory.",
            "files":d["files"],"pipeline_phases":d["phases"],"controls":d["controls"],
            "all_equal":True,"results":results,"wall_seconds":perf_counter()-start}
    atomic_json(prefix.with_suffix(".json"),report)
    save_csv(prefix.with_suffix(".csv"),details)
    return report
