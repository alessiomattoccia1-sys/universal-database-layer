# Build the UDL v1.1 manuscript

**Universal Database Layer**  
*From Gigabytes to Virtual Exabytes*  
Selective Semantic Access across Heterogeneous Sources: Physical Benchmarks and Calibrated Simulation  
**Research Edition 1.0 — 2026**

[Citation draft](CITATION.bib) · [Readme](README.md)

The source archive includes the main file, sections, all vector figures, BibTeX metadata, and the generated `references.bbl`. It compiles offline with an installed TeX distribution that provides Latin Modern, microtype, AMS Math, booktabs, tabularx, graphics, geometry, fancyhdr, and hyperref. The figure PDFs and bibliography are ready to typeset.

```sh
sh build_article.sh
```

This runs pdfLaTeX twice. An existing Tectonic bundle can be used instead by setting `TECTONIC` to its executable and `TECTONIC_CACHE_DIR` to the prepared resource cache. The build always passes `--only-cached` to Tectonic. The PDF is written beside the manuscript.

To update the bibliography, temporarily replace `\input{references.bbl}` with `\bibliographystyle{unsrt}` and `\bibliography{references}`, compile and run BibTeX, then copy the generated `.bbl` to `references.bbl` and restore the original input line. The paper requires no experimental runtime or protected data to compile.


The archive also carries the claim matrix and reduced editorial tables and script. Those materials are for audit and are unnecessary for typesetting. Recomputing the tables from the original observations requires authorized access to the frozen ME01 custody tree. The relative evidence links in the matrix refer to that tree and to the full RV02 delivery.

The archive includes the vector figure generator in `supplementary_material/make_figures.py`. Run it with Python 3 and ReportLab 4.4.9 from the source archive. It reads the included reduced plot data in `supplementary_material/derived.json`. The shipped PDFs can be used directly for typesetting.
