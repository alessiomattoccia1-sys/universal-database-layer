# Install the public core

Use Python 3.12 or newer on a platform for which the pinned DuckDB and psycopg dependencies are available. The clean-install check used Python 3.12 on macOS ARM64.

~~~sh
git clone https://github.com/alessiomattoccia1-sys/universal-database-layer.git
cd universal-database-layer
python3.12 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m pip check
.venv/bin/python -I -m unittest discover -s udl/tests -v
.venv/bin/python -I udl/tests/test_core.py new-smoke-run
~~~

Use a new writable directory for each smoke run. The default tests require no service, historical adapter, or model. They exercise SQLite and DuckDB and conventional B/D. For the optional historical adapter see [UDL source notes](udl/README.md). PostgreSQL and the local language runtime are required by the relevant [demonstrations](udl/demos/README.md).
