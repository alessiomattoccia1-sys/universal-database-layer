# Build manuscript v1.5

From this directory, run **sh build_article.sh 1.5**. The build uses pdfLaTeX twice with shell escape disabled. Alternatively set **TECTONIC** to Tectonic 0.15.0 and **TECTONIC_CACHE_DIR** to an installed TeX resource bundle. Tectonic uses cached resources only. Both builds use the included vector figures and typeset bibliography. No scientific software, restricted data or internet access is required after TeX installation.

To rebuild the figures independently, install ReportLab 4.4.9 and run **python3 supplementary_material/make_figures.py** from this directory. The reduced data and figure script are included.
