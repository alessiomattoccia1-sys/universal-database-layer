# Architecture

The core turns a typed request into candidate paths through a graph of declared source-role relationships. It enforces tenant and field policy before connector reads, executes bound filters on the sources, handles effective dates, and retains execution trace entries. Declared mappings delimit the supported semantic task.

| Component | Implementation |
|---|---|
| Typed requests and query execution | [engine.py](udl/code/engine.py) validates intent and uses the SQL connectors for SQLite, DuckDB and PostgreSQL. DuckDB also queries Parquet and JSON. |
| Conventional navigation | [udl_navigation.py](udl/code/udl_navigation.py) walks paths and persists conventional procedure shapes in a SQLite store keyed by graph, versions and policy epoch. B scans outgoing edges; D indexes outgoing edges. Cached shapes contain no source records. |
| Historical C substrate | A separate adapter provides access to the original traversal and workspace modules when it is supplied under the applicable rights. The historical adapter and the native components are outside the repository. |
| Language interface | [language.py](udl/code/language.py) parses local model output to a restricted intermediate representation. A trace demonstrates the execution of the emitted plan. The paper documents a customer/vehicle intent error. |
| Research comparisons | [bench.py](udl/code/bench.py), [scale.py](udl/code/scale.py), [simulate.py](udl/code/simulate.py), and [external.py](udl/code/external.py) contain the workers. The archived experiments used frozen ME01 dependencies and fixtures. |

The public conventional navigation implementation removes the historical adapter requirement for B and D. The frozen implementation and outputs remain in research custody. Published benchmark values describe the frozen configuration.
