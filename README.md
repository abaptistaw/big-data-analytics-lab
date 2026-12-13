# Big Data Analytics Lab

Laboratorio de ingeniería de datos y analítica comercial local. Genera
cinco millones de líneas de venta ficticias, transforma los importes a un
esquema tipado, valida las representaciones y compara CSV, Parquet y DuckDB.

[English](README.en.md) · [Metodología](docs/METHODOLOGY.md) · [Pruebas y estado](benchmarks/RESULTS.md)

![Comparación real de tiempos de consulta y tamaños con cinco millones de registros](docs/assets/storage-benchmark.png)

## Resultados reales

5 millones de líneas de venta simuladas, 100 empresas ficticias, cero filas
inválidas según los controles y consultas idénticas en los tres formatos.
En el equipo Windows del propietario, los tiempos de preparación medidos
sumaron 55,02 segundos y el benchmark demoró 29,97 segundos.

| Representación | Tamaño curado | Consulta empresa/mes |
|---|---:|---:|
| CSV | 418,17 MiB | 1296,306 ms |
| Parquet Zstd | 111,24 MiB | 116,915 ms |
| DuckDB nativo | 212,76 MiB | 17,496 ms |

**73,40 %** menos almacenamiento con Parquet respecto al CSV y **74,09 veces**
más rapidez de DuckDB nativo en esa consulta concreta. Es un experimento local
con datos sintéticos, mismo motor SQL y caché de sistema no controlada.

[Informe real 5M JSON](benchmarks/win10-5000000.json) · [CSV detallado](benchmarks/win10-5000000.csv) · [Informe 100K](benchmarks/win10-100000.json)

## Instalación y primera prueba en Windows

Extrae el ZIP en una carpeta nueva. Abre PowerShell desde la carpeta del proyecto:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\INSTALL.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\PREPARE.ps1 -Rows 100000
powershell -NoProfile -ExecutionPolicy Bypass -File .\BENCHMARK.ps1 -Rows 100000
```

Python 3.13 es el entorno previsto. Se instala DuckDB, psutil y Streamlit en
`.venv`; no se modifica el Python global ni Ollama. Revisa los scripts antes
de ejecutarlos. Se necesita Internet para instalar dependencias si faltan.
Si alguna prueba falla, detén el proceso y conserva el mensaje de error.

## Prueba de cinco millones

Solo después de que las pruebas y el benchmark de 100.000 terminen correctamente:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\PREPARE.ps1 -Rows 5000000
powershell -NoProfile -ExecutionPolicy Bypass -File .\BENCHMARK.ps1 -Rows 5000000
```

Los dos conjuntos permanecen en carpetas distintas bajo `data/`. La
preparación reserva un estimado de unos 3,5 GiB de espacio libre para el conjunto
grande; no sobrescribe uno existente. Conserva archivos crudos, CSV curado,
Parquet curado, base DuckDB y manifiesto. Si la preparación se interrumpe deja
una carpeta parcial identificada, no una carpeta de datos válidos.

El benchmark genera:

- `benchmarks/local-100000.json` y `.csv`.
- `benchmarks/local-5000000.json` y `.csv`.

El informe incluye tamaños, tiempos de transformación, mediana y rango de
ejecución, muestras RSS y verificación de que las cinco consultas produzcan
resultados iguales. La memoria RSS es de todo el proceso y está muestreada;
no representa memoria exclusiva de una consulta. Los tiempos son de repetición
con calentamiento, no una comparación de arranque en frío.

## Interfaz de análisis

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\RUN.ps1
```

La pestaña Benchmark permite leer los informes reales incluidos sin generar datos. Con un conjunto local preparado, la interfaz ofrece indicadores, evolución mensual, categorías, regiones,
filtro por empresa ficticia, comparación de formatos, resultados del benchmark y
validación del ETL. No acepta SQL libre. La base se abre en solo lectura y el
servidor queda limitado a loopback.

## Datos y supuestos

Los datos son **completamente ficticios**, con 100 empresas simuladas, nueve
departamentos de Bolivia, ocho categorías, tres canales y fechas de 2025.
Las cantidades monetarias se representan en centavos enteros de boliviano
simulado. Utilidad bruta significa ingreso neto menos costo del producto;
no representa utilidad contable real. Se simulan también ventas con margen
negativo para explorar futuros casos de analítica.

La comparación utiliza DuckDB en las tres representaciones. No es una
comparación entre tres bases de datos diferentes, ni una arquitectura Big Data
distribuida. Buscamos medir procesamiento analítico local a escala creciente.

**Estado:** se recibieron y verificaron los informes de 100.000 y 5.000.000
de registros reales ejecutados en el equipo del propietario. Las cifras
coinciden con los controles y hashes independientes de SQLite para 100.000.
La captura de la aplicación original muestra los indicadores correctos.
Se corrigió el gráfico apilado de ingresos/utilidad y se añadió consulta de
informes reales sin generar datos. La interfaz modificada solo se ha
compilado, no se ha ejecutado en el entorno de empaquetado. No se recibió la
consola de la suite de integración del instalador y el flujo inicial de CI de GitHub se ejecutó correctamente.

Véase [licencia](LICENSE), [metodología](docs/METHODOLOGY.md) y
[dependencias](docs/THIRD_PARTY.md).
