"""Optional chart generator. Reads measured report; requires matplotlib."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, FixedFormatter

ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/"benchmarks/win10-5000000.json").read_text(encoding="utf-8"))
labels=["Global KPIs","Monthly sales","Category/channel","Company + month","Top companies"]
formats=[("csv","CSV","#64748b"),("parquet","Parquet","#2980b9"),("duckdb","DuckDB","#087f72")]
fig,(a,b)=plt.subplots(1,2,figsize=(12.5,6.1),dpi=165,gridspec_kw={"width_ratios":[1.85,1]})
fig.patch.set_facecolor("#f8fafc")
for ax in (a,b):
    ax.set_facecolor("#f8fafc")
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0,pad=8,colors="#334155")
    ax.grid(axis="x",color="#dbe3ee",linewidth=.8,zorder=0)
y=np.arange(5)
for offset,(fmt,label,color) in zip([-.24,0,.24],formats):
    values=[q["formats"][fmt]["median_ms"] for q in d["results"].values()]
    a.scatter(values,y+offset,label=label,s=57,color=color,zorder=4)
    for yy,v in zip(y+offset,values):
        a.annotate(f"{v:,.0f}",(v,yy),xytext=(7,0),textcoords="offset points",va="center",fontsize=8.5,color="#172b43")
a.set_yticks(y,labels,fontsize=10);a.invert_yaxis()
a.set_xscale("log");a.set_xlim(10,2500)
a.xaxis.set_major_locator(FixedLocator([10,30,100,300,1000]))
a.xaxis.set_major_formatter(FixedFormatter(["10","30","100","300","1,000"]))
a.set_xlabel("Median query time (ms) — log scale",fontsize=10)
a.set_title("Query latency",loc="left",fontweight="bold",color="#172b43",pad=15)
a.legend(loc="upper left",bbox_to_anchor=(0,-.13),ncol=3,frameon=False,fontsize=9)
sizes=[d["files"][f]["bytes"]/1024**2 for f,_,_ in formats]
b.barh(range(3),sizes,color=[f[2] for f in formats],height=.52,zorder=3)
for i,v in enumerate(sizes): b.text(v+9,i,f"{v:.1f}",va="center",color="#172b43",fontsize=10)
b.set_yticks(range(3),[f[1] for f in formats]);b.invert_yaxis();b.set_xlim(0,500)
b.set_xticks([0,100,200,300,400])
b.set_xlabel("Curated file size (MiB)",fontsize=10)
b.set_title("Storage footprint",loc="left",fontweight="bold",color="#172b43",pad=15)
fig.text(.045,.94,"Five million sales lines, three storage representations",fontsize=20,fontweight="bold",color="#172b43")
fig.text(.045,.88,"Real Windows 10 / HDD benchmark · DuckDB 1.5.6 · 4 threads · 3 measured repetitions",fontsize=11,color="#53657b")
fig.text(.045,.035,"Same DuckDB engine, identical ordered outputs; warm/repeated cache. Synthetic data. Raw input CSV excluded from file-size chart.",fontsize=9,color="#53657b")
fig.subplots_adjust(left=.18,right=.965,top=.76,bottom=.24,wspace=.48)
fig.savefig(ROOT/"docs/assets/storage-benchmark.png",facecolor=fig.get_facecolor())
