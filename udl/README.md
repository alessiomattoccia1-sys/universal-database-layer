# UDL core source

This directory contains an unchanged selection of the UDL-ME01 Research Edition source, including the query layer, source connectors, benchmarking modules and three demo entry points. The pinned dependencies are listed in [requirements.txt](requirements.txt).

The core imports `e08_navigation.Navigation` for both C and D. Supply a copy of the E09-R3 adapter and its Dioscuroi sources for which you have permission. Obtain the historical adapter and the two native components separately from their rights holders.

| Historical dependency | Revision used in ME01 |
|---|---|
| E09-R3 adapter | `ff29d707a5a405348afeb20385f2ce77913edd0a` |
| Dioscuroi E04 | `0ec14cbf96d4af3fb05abecade7c6ba64531d419` |
| Dioscuroi E06 | `7db1580276e3547254db16eb26dce0fbaf5e4844` |

With an authorized adapter available, the included SQLite smoke test uses a new synthetic database and checks C and D lookup, tenant isolation and revocation. Run from this directory, setting `ME_NATIVE` to the authorized E09-R3 root first.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
PYTHONPATH="$PWD/code:$ME_NATIVE/code" .venv/bin/python tests/test_core.py fresh-smoke
```

The public delivery verifies source syntax and the paper build. The ME01 record documents the original clean-core run with the historical dependency in place. The complete campaign and the three research demos require the separately held fixtures and runtime setup.

| Demo | Entry point |
|---|---|
| Automotive Traceability | `demos/cli.py automotive` |
| Supply Chain Explorer | `demos/cli.py supply` and `demos/supply_view.py` |
| Enterprise Data Explorer | `demos/cli.py enterprise` with the authorized local language-model runtime |

Research results, limits and the local replay scope are in the [manuscript](../paper/UDL_articolo_scientifico_v1.1.pdf).
