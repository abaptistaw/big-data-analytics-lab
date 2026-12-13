"""Read-only Streamlit dashboard: synthetic analytics and saved evidence."""
import json
from pathlib import Path

import streamlit as st
from sales_lab import __version__
from sales_lab.engine import connect_format
from sales_lab.pipeline import load_manifest
from sales_lab.queries import QUERY_LABELS

ROOT=Path(__file__).resolve().parent
CATEGORY_ES={"Food":"Alimentos","Electronics":"Electrónica","Home":"Hogar","Stationery":"Papelería","Apparel":"Ropa","Hardware":"Ferretería","Personal care":"Cuidado personal","Sports":"Deportes"}
st.set_page_config(page_title="Big Data Analytics Lab",page_icon="📊",layout="wide")
lang=st.sidebar.radio("Language / Idioma",["es","en"],format_func=lambda v:"Español" if v=="es" else "English")
def tr(es,en):
    return es if lang=="es" else en

def bs(cents):
    return f"Bs {(cents or 0)/100:,.2f}"

def mib(value):
    return value/1024**2

st.title("Big Data Analytics Lab")
st.caption(tr("Ventas simuladas · DuckDB · CSV · Parquet","Synthetic sales · DuckDB · CSV · Parquet"))
st.sidebar.caption(f"v{__version__} · "+tr("Ejecución local","Local execution"))
folders=sorted((ROOT/"data").glob("sales-*/manifest.json"),key=lambda x:int(x.parent.name.removeprefix("sales-")) if x.parent.name.removeprefix("sales-").isdigit() else 0)
manifest=None
folder=None
token=None
if folders:
    chosen=st.sidebar.selectbox(tr("Conjunto de datos","Dataset"),folders,index=len(folders)-1,format_func=lambda p:p.parent.name)
    try:
        manifest=load_manifest(chosen.parent)
        folder=chosen.parent
        token=chosen.stat().st_mtime_ns
    except (ValueError,OSError) as e:
        st.sidebar.error(str(e))
tabs=st.tabs([tr("Explorar ventas","Sales explorer"),tr("Benchmark","Benchmark"),tr("Calidad y ETL","Quality & ETL")])

@st.cache_data(show_spinner=False)
def analytics(location,manifest_token,company):
    # Parameterized, read-only queries, bounded aggregate outputs.
    where="WHERE (?=0 OR company_id=?)"
    args=[company,company]
    with connect_format(location,"duckdb") as conn:
        totals=conn.execute(f"""SELECT COUNT(*),COALESCE(SUM(revenue_cents),0),COALESCE(SUM(profit_cents),0),
            COALESCE(SUM(CASE WHEN profit_cents<0 THEN 1 ELSE 0 END),0)
            FROM sales_data {where}""",args).fetchone()
        monthly=conn.execute(f"""SELECT SUBSTR(CAST(sale_date AS VARCHAR),1,7) AS month,
            SUM(revenue_cents),SUM(profit_cents) FROM sales_data {where}
            GROUP BY 1 ORDER BY 1""",args).fetchall()
        bycat=conn.execute(f"""SELECT category,SUM(revenue_cents),SUM(profit_cents)
            FROM sales_data {where} GROUP BY 1 ORDER BY 2 DESC,1""",args).fetchall()
        region=conn.execute(f"""SELECT region,SUM(revenue_cents),SUM(profit_cents)
            FROM sales_data {where} GROUP BY 1 ORDER BY 2 DESC,1""",args).fetchall()
    return totals,monthly,bycat,region

with tabs[0]:
    if manifest is None:
        st.info(tr("No hay un conjunto local preparado. Puedes consultar los informes reales incluidos en Benchmark sin generar datos. Para explorar ventas, ejecuta PREPARE.ps1.","No local dataset prepared. Open Benchmark to view included real reports without generating data. Run PREPARE.ps1 to explore sales."))
        st.code("powershell -NoProfile -ExecutionPolicy Bypass -File .\\PREPARE.ps1 -Rows 100000",language="powershell")
    else:
        st.subheader(tr("Resumen de ventas simuladas","Synthetic sales overview"))
        company=st.selectbox(tr("Empresa ficticia","Fictional company"),[0]+list(range(1,min(manifest["rows"],100)+1)),
                             format_func=lambda i:tr("Todas","All") if i==0 else f"EMP-{i:03}")
        try:
            with st.spinner(tr("Consultando datos locales...","Querying local data...")):
                totals,monthly,bycat,regions=analytics(str(folder),token,company)
            cols=st.columns(4)
            cols[0].metric(tr("Líneas de venta","Sales lines"),f"{totals[0]:,}")
            cols[1].metric(tr("Ingresos netos","Net revenue"),bs(totals[1]))
            cols[2].metric(tr("Utilidad bruta","Gross profit"),bs(totals[2]))
            cols[3].metric(tr("Líneas con pérdida","Loss-making lines"),f"{totals[3]:,}")
            revenue=tr("Ingresos (millones Bs)","Revenue (million Bs)")
            profit=tr("Utilidad (millones Bs)","Profit (million Bs)")
            if monthly:
                st.subheader(tr("Evolución mensual","Monthly trend"))
                st.line_chart([{tr("Mes","Month"):m,revenue:r/100_000_000,profit:p/100_000_000} for m,r,p in monthly],
                              x=tr("Mes","Month"),y=[revenue,profit])
            left,right=st.columns(2)
            with left:
                st.subheader(tr("Ventas por categoría","Sales by category"))
                if bycat:
                    st.bar_chart([{tr("Categoría","Category"):(CATEGORY_ES.get(c,c) if lang=="es" else c),revenue:r/100_000_000,profit:p/100_000_000} for c,r,p in bycat],
                                 x=tr("Categoría","Category"),y=[revenue,profit],stack=False)
            with right:
                st.subheader(tr("Ventas por departamento","Sales by region"))
                if regions:
                    st.dataframe([{tr("Departamento","Region"):c,revenue:round(r/100_000_000,2),profit:round(p/100_000_000,2)}
                                  for c,r,p in regions],hide_index=True,use_container_width=True)
            st.caption(tr("Datos ficticios. Utilidad = ingresos netos menos costo de producto; no es utilidad contable real.","Fictional data. Profit = net revenue minus product cost; not real accounting income."))
        except Exception as exc:
            st.error(tr("No se pudo consultar DuckDB: ","Could not query DuckDB: ")+str(exc))


chosen_report=None
with tabs[1]:
    st.subheader(tr("Comparación reproducible de almacenamiento","Reproducible storage comparison"))
    reports=[p for p in [ROOT/"benchmarks"/"win10-5000000.json",ROOT/"benchmarks"/"win10-100000.json"] if p.exists()]
    if manifest:
        local=ROOT/"benchmarks"/f"local-{manifest['rows']}.json"
        if local.exists(): reports.insert(0,local)
    if not reports:
        st.info(tr("Ejecuta BENCHMARK.ps1 para generar tiempos reales.","Run BENCHMARK.ps1 to generate measured timings."))
    else:
        labels=lambda p:("Local · " if p.name.startswith("local-") else tr("Informe real incluido · ","Bundled real report · "))+f"{int(p.stem.split('-')[-1]):,} "+tr("filas","rows")
        report_path=st.selectbox(tr("Informe","Report"),reports,format_func=labels)
        try:
            report=json.loads(report_path.read_text(encoding="utf-8"))
            if report_path.name.startswith("local-") and (manifest is None or report["rows"]!=manifest["rows"] or report["seed"]!=manifest["seed"] or report["files"]!=manifest["files"] or report["controls"]!=manifest["controls"]):
                raise ValueError(tr("El benchmark no corresponde al manifiesto del conjunto actual.","Benchmark does not match current dataset manifest."))
            chosen_report=report
            st.caption(f"DuckDB {report['duckdb_version']} · {report['system']} · {report['threads']} "+tr("hilos","threads"))
            cols=st.columns(3)
            cols[0].metric(tr("Filas","Rows"),f"{report['rows']:,}")
            cols[1].metric(tr("Benchmark total","Total benchmark"),f"{report['wall_seconds']:.2f} s")
            cols[2].metric(tr("Consultas equivalentes","Equivalent queries"),f"{sum(x['equal_outputs'] for x in report['results'].values())}/{len(report['results'])}")
            sizes=[{"Formato":tag,"MiB":round(mib(report["files"][fmt]["bytes"]),2)} for fmt,tag in (("csv","CSV"),("parquet","Parquet"),("duckdb","DuckDB"))]
            st.bar_chart(sizes,x="Formato",y="MiB")
            st.caption(tr("Archivos curados equivalentes; CSV original excluido de la comparación de almacenamiento.","Equivalent curated files; raw CSV excluded from storage comparison."))
            opts=list(report["results"])
            q=st.selectbox(tr("Consulta","Query"),opts,format_func=lambda v:QUERY_LABELS[v][1 if lang=="es" else 0])
            item=report["results"][q]
            table=[{"Format":fmt.upper(),tr("Mediana (ms)","Median (ms)"):round(s["median_ms"],2),
                    tr("RSS máximo muestreado (MiB)","Max sampled RSS (MiB)"):round(mib(s["max_sampled_rss_bytes"]),2)}
                   for fmt,s in item["formats"].items()]
            st.bar_chart(table,x="Format",y=tr("Mediana (ms)","Median (ms)"))
            st.dataframe(table,hide_index=True,use_container_width=True)
            base=item["formats"]["csv"]["median_ms"]
            native=item["formats"]["duckdb"]["median_ms"]
            if native>0:
                st.metric(tr("Aceleración DuckDB vs CSV (esta consulta)","DuckDB vs CSV speedup (this query)"),f"{base/native:.2f}×")
            st.caption(tr("Mismo motor SQL, caché de sistema no controlada, una ronda de calentamiento, orden rotativo. RSS de proceso muestreada; no memoria exclusiva de una consulta.","Same SQL engine, uncontrolled OS cache, one warm-up, rotating order. Sampled process RSS, not isolated query memory."))
            st.json({"threads":report["threads"],"memory_gb":report["memory_gb"],"repeats":report["repeats"],"duckdb":report["duckdb_version"]},expanded=False)
            st.download_button(tr("Exportar informe JSON","Download JSON report"),report_path.read_bytes(),file_name=report_path.name,mime="application/json")
            report_csv=report_path.with_suffix(".csv")
            if report_csv.exists():
                st.download_button(tr("Exportar CSV","Download CSV"),report_csv.read_bytes(),file_name=report_csv.name,mime="text/csv")
        except (ValueError,KeyError,OSError,TypeError) as e:
            st.error(str(e))
with tabs[2]:
    st.subheader(tr("Validación de los datos","Data validation"))
    evidence=manifest or chosen_report
    if evidence:
        st.caption(tr("Conjunto local preparado","Prepared local dataset") if manifest else tr("Informe real seleccionado","Selected real report"))
        cols=st.columns(3)
        cols[0].metric(tr("Filas","Rows"),f"{evidence['rows']:,}")
        cols[1].metric(tr("Empresas","Companies"),evidence["controls"]["companies"])
        cols[2].metric(tr("Filas inválidas","Invalid rows"),evidence["controls"]["invalid_rows"])
        phases=evidence.get("phases",evidence.get("pipeline_phases",{}))
        st.dataframe([{"Phase":k,"Seconds":round(v,3)} for k,v in phases.items()],hide_index=True,use_container_width=True)
        st.caption(tr("El generador calcula los controles de manera independiente; la preparación exige coincidencia exacta en los tres formatos. No es validación contra datos de clientes.","Generator controls are independently computed; preparation requires exact agreement across three formats. No real customer validation."))
        st.json(evidence["controls"],expanded=False)
    else:
        st.info(tr("Selecciona un informe o prepara los datos.","Select a report or prepare a dataset."))
