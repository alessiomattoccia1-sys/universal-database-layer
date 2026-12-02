# Build the UDL scientific article

The source archive includes the v1.3 main file, sections, all vector figures, BibTeX metadata, the generated references.bbl and the article license. It compiles offline with an installed TeX distribution that provides Latin Modern, microtype, AMS Math, booktabs, tabularx, graphics, geometry, fancyhdr, and hyperref.

~~~sh
sh build_article.sh 1.3
~~~

This runs pdfLaTeX twice. An existing Tectonic bundle can be used instead by setting TECTONIC to its executable and TECTONIC_CACHE_DIR to the prepared resource cache. The build always passes --only-cached to Tectonic. The PDF is written beside the manuscript.

Build archived v1.1 or v1.2 from the full GitHub repository by passing 1.1 or 1.2. The source archive is for v1.3. The paper requires no experimental runtime or protected data. The optional figure generator in the GitHub repository uses Python 3, ReportLab 4.4.9 and the reduced derived.json. Starting from the included vector PDFs needs no figure regeneration.
