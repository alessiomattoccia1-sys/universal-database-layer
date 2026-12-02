#!/bin/sh
set -eu

version=${1:-1.3}
case "$version" in
    1.1|1.2|1.3) ;;
    *) printf 'Unsupported manuscript version: %s\n' "$version" >&2; exit 64 ;;
esac
stem="UDL_articolo_scientifico_v$version"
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
