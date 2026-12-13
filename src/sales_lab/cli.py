"""Command-line entrypoint for the reproducible lab."""
import argparse
from pathlib import Path
import sys
from .generator import DEFAULT_ROWS,SEED
from .pipeline import prepare,data_folder,load_manifest
from .benchmark import run_benchmark
from .engine import connect_format,controls
from .queries import FORMATS

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for cmd in ("prepare","benchmark","verify"):
        p=sub.add_parser(cmd)
        p.add_argument("--rows",type=int,default=DEFAULT_ROWS)
        p.add_argument("--data",default="data")
        p.add_argument("--threads",type=int,default=4)
        p.add_argument("--memory-gb",type=int,default=4)
        if cmd=="prepare": p.add_argument("--seed",type=int,default=SEED)
        if cmd=="benchmark":
            p.add_argument("--repeats",type=int,default=3)
            p.add_argument("--output",default=None)
    args=parser.parse_args(argv)
    try:
        if args.command=="prepare":
            folder,d=prepare(args.data,args.rows,args.seed,args.threads,args.memory_gb,progress=lambda s:print(s,flush=True))
            print(f"Prepared {folder}; rows={d['rows']:,}; companies={d['controls']['companies']:,}")
        elif args.command=="benchmark":
            folder=data_folder(args.data,args.rows)
            output=Path(args.output or f"benchmarks/local-{args.rows}")
            report=run_benchmark(folder,output,args.repeats,args.threads,args.memory_gb,progress=lambda s:print(s,flush=True))
            print(f"All 5 query outputs equal across formats: {report['all_equal']}")
            print(f"Saved {output.with_suffix('.json')} and {output.with_suffix('.csv')}")
        else:
            folder=data_folder(args.data,args.rows)
            d=load_manifest(folder)
            for fmt in FORMATS:
                with connect_format(folder,fmt,args.threads,args.memory_gb) as c:
                    if controls(c)!=d["controls"]: raise ValueError(f"Integrity check failed: {fmt}")
                print(f"{fmt}: verified")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
