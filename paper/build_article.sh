#!/bin/sh
set -eu

stem=UDL_articolo_scientifico_v1.1
mkdir -p build/tex

if [ -n "${TECTONIC:-}" ]; then
    "$TECTONIC" -X compile --only-cached --untrusted --keep-logs \
        --keep-intermediates --outdir build/tex "$stem.tex"
else
    pdflatex -no-shell-escape -halt-on-error -file-line-error \
        -interaction=nonstopmode -output-directory=build/tex "$stem.tex"
    pdflatex -no-shell-escape -halt-on-error -file-line-error \
        -interaction=nonstopmode -output-directory=build/tex "$stem.tex"
fi
cp "build/tex/$stem.pdf" "$stem.pdf"
