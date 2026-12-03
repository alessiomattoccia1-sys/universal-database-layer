# UDL core source

[Install and test](../INSTALL.md) the public Python package. Conventional B and D use the first-party navigation store and can be run with fresh synthetic fixtures. [Architecture](../ARCHITECTURE.md) · [Demonstrations](demos/README.md)

Historical C requires a separately authorized adapter and native runtime.

| Historical dependency | Revision used in ME01 |
|---|---|
| Experimental Navigation Adapter | ff29d707a5a405348afeb20385f2ce77913edd0a |
| Mobile Graph Traversal and Verification Module | 0ec14cbf96d4af3fb05abecade7c6ba64531d419 |
| Mobile Graph Workspace Management Module | 7db1580276e3547254db16eb26dce0fbaf5e4844 |

With a correctly configured authorized adapter, add its module directory to PYTHONPATH and invoke the test script with --native in a new work directory. The clean-core route does not need those components. The archived ME01 results describe the original frozen configuration and dependencies.
