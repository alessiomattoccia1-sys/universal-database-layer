# Research demonstrations

Generate a new synthetic fixture with the installed public package and a dedicated, empty PostgreSQL database. The commands below assume an isolated local instance. Set UDL_DEMO_DSN to its DSN, keeping any credentials in your local configuration. Use a short socket path on macOS and choose fresh work directories.

~~~sh
.venv/bin/python -I udl/demos/prepare.py --banks ./demo-banks --postgres "$UDL_DEMO_DSN"
.venv/bin/python -I udl/demos/cli.py automotive --banks ./demo-banks --postgres "$UDL_DEMO_DSN" --work ./demo-auto
.venv/bin/python -I udl/demos/cli.py supply --banks ./demo-banks --postgres "$UDL_DEMO_DSN" --work ./demo-supply
.venv/bin/python -I udl/demos/supply_view.py 7 --banks ./demo-banks --postgres "$UDL_DEMO_DSN" --work ./demo-detail
.venv/bin/python -I udl/demos/cli.py enterprise --banks ./demo-banks --postgres "$UDL_DEMO_DSN" --work ./demo-enterprise
~~~

The three entry points use the same executor and a generated declared catalog.

- **Automotive Traceability** queries the CRM, ERP, MES, WMS, SCM, QMS and DMS chain for a delivery identifier. The fixture uses SQLite, DuckDB, PostgreSQL, Parquet and JSON.
- **Supply Chain Explorer** queries a lot-to-vehicle path. The detailed interface also requests components, suppliers and deliveries. The synthetic fixture has no commercial product catalog.
- **Enterprise Data Explorer** produces a typed intent with a separately installed local model. Set ME_LLAMA to the llama-server executable and ME_MODEL to the authorized GGUF path. The paper records a request for customer 16 interpreted as vehicle 16. The printed trace records the executed route within the stated experimental scope. Human intent still needs separate validation.

Research demo runs must be kept separate from frozen scientific observations. See the [paper](../../paper/v1.5/UDL_articolo_scientifico_v1.5.pdf) for recorded cases and limitations.
