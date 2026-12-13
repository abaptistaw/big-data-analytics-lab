# Publicar el proyecto de portafolio

Nombre sugerido: `big-data-analytics-lab`.

Descripción:

> Reproducible local data engineering benchmark over five million synthetic sales lines, comparing CSV, Parquet and DuckDB.

Temas sugeridos: `python`, `duckdb`, `parquet`, `data-engineering`, `analytics`, `etl`, `benchmark`, `streamlit`.

Crear un repositorio vacío, público, sin README, licencia o gitignore
automáticos. Antes de subir, revisar el titular de la licencia MIT,
los resultados y la decisión de hacerlos públicos. Este ZIP no incluye
datos voluminosos, claves, modelos, entornos virtuales o los archivos locales
de preparación. Confirmar que los archivos bajo data/ se mantienen ignorados.

Desde una copia nueva del portafolio, verificar el contenido:

```powershell
git init -b main
git add .
git status --short
git diff --cached --stat
```

Solo tras verificar lista de archivos, cuenta y destino:

```powershell
git commit -m "feat: publish big data analytics portfolio lab"
git remote add origin URL_DEL_REPOSITORIO
git push -u origin main
```

Sustituir URL_DEL_REPOSITORIO por la URL del repositorio vacío. Verificar
el README y las cuatro ejecuciones de GitHub Actions antes de considerar la
publicación validada. La app puede mostrar los informes reales incluidos
sin generar 5 millones de filas. El conjunto de desarrollo queda separado.
