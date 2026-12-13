# External components

The project source and invented data generation code are MIT licensed.
Dependencies are not included in this ZIP. Consult their upstream licenses
and installed versions before redistribution.

- DuckDB: https://github.com/duckdb/duckdb
- psutil: https://github.com/giampaolo/psutil
- Streamlit (optional interface): https://github.com/streamlit/streamlit

No paid inference API or GPU is required. There are no secret/API-key
configuration files. Runtime dependency ranges are bounded but are not a
locked or security-audited dependency set. INSTALL.ps1 records actual
installed versions in the ignored requirements-local.txt.

The optional README chart generator uses matplotlib (not a runtime dependency
of the lab): https://github.com/matplotlib/matplotlib
