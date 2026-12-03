# Third-party notices

## Separately installed software

| Component and verified installation version | Upstream terms |
|---|---|
| DuckDB 1.4.4 | [MIT](https://github.com/duckdb/duckdb/blob/v1.4.4/LICENSE) |
| Psycopg 3.2.13 and psycopg-binary 3.2.13 | [LGPL-3.0-only](https://github.com/psycopg/psycopg/blob/3.2.13/LICENSE.txt). The binary wheel is installed from its publisher, including its applicable native notices. |
| typing-extensions 4.16.0 | [PSF-2.0](https://pypi.org/project/typing-extensions/4.16.0/) |
| CPython, SQLite and PostgreSQL | [Python Software Foundation licensing](https://docs.python.org/3/license.html), [SQLite public-domain dedication](https://sqlite.org/copyright.html), [PostgreSQL License](https://www.postgresql.org/about/licence/). |
| setuptools 80.9.0, wheel 0.45.1 | [MIT](https://pypi.org/project/setuptools/80.9.0/), [MIT](https://pypi.org/project/wheel/0.45.1/). |
| Optional figure regeneration and paper compilation | [ReportLab](https://pypi.org/project/reportlab/4.4.9/), [Tectonic](https://github.com/tectonic-typesetting/tectonic), [TeX Live licensing](https://www.tug.org/texlive/copying.html). |

The distribution references these dependencies. It neither vendors nor relicenses their distributions, libraries, fonts or extensions.

## Historical and upstream research materials

- The archived C arm used the historical Experimental Navigation Adapter and the original traversal and workspace modules. Their revisions are identified in the paper. These sources are outside the distribution.
- The language arm used [llama.cpp](https://github.com/ggml-org/llama.cpp) and [Qwen2.5-3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/blob/7dabda4d13d513e3e842b20f0d435c732f172cbe/LICENSE), Q4_K_M at revision 7dabda4d13d513e3e842b20f0d435c732f172cbe under the Qwen Research License Agreement. They must be acquired separately under the applicable terms.
- [NYC Taxi & Limousine Commission Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), [PROJ](https://proj.org/), and the [ICDE 2021 Valentine datasets](https://doi.org/10.5281/zenodo.5084605) remain subject to upstream terms. No raw third-party data or external GOLD is included. The paper cites their provenance and reports derived observations.
