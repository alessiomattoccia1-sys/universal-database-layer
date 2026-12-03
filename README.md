# Universal Database Layer

## From Gigabytes to Virtual Exabytes

**Selective Semantic Access across Heterogeneous Sources: Physical Benchmarks and Calibrated Simulation**  
**Research Edition 1.0 — 2026** · Alessio Mattoccia, Independent Researcher

UDL compiles typed questions against declared relationships and executes constrained reads at heterogeneous sources. This research release includes the original UDL core and the scientific article.

- [Scientific article v1.5](paper/v1.5/UDL_articolo_scientifico_v1.5.pdf) · [LaTeX source](paper/v1.5/UDL_articolo_scientifico_v1.5.tex) · [Build the paper](paper/v1.5/README_BUILD.md)
- [Install the core](INSTALL.md) · [Architecture](ARCHITECTURE.md) · [Demonstrations](udl/demos/README.md)
- [Benchmark evidence](evidence/README.md) · [Reproducibility](REPRODUCIBILITY.md) · [Integrity manifest](MANIFEST.sha256) · [Citation](CITATION.cff)

![UDL architecture for the constrained ME01 workload](paper/v1.5/figures/01-architecture.png)

| ME01 evidence | Scope |
|---|---|
| Physical measurements | Bounded indexed lookups on files up to 11.395 GB. The observed p95 layer residual ratio was 0.751 as stored bytes grew 100.078-fold. Median traced scans grew 356.03-fold. The separate 1,000-file SQLite catalog test used one admitted edge. |
| Calibrated simulation | 21 virtual scenarios up to a modeled logical 1 EB, 100,000 sources and one million descriptors. Source service times come from the model. |
| Negative findings | The descriptive global precision was 300/337 (89.02%) against a 99% target. The experiment did not support a DBP-specific advantage or general autonomous integration. Independent replication is pending. |
| Laboratory maturity | Internal estimate TRL 4 for the tested components. Field readiness and readiness for the subsequent qualification phase remain NO-GO. |

The conventional B and D software paths install independently. Reproducing the historical C arm requires separately authorized components. The software is [Apache-2.0](LICENSE). The article, original LaTeX and original figures are [CC BY 4.0](paper/LICENSE). [License scopes and exclusions](LICENSING.md)
