#!/bin/sh
# PROTOTIPO (#221): rigenera SVG e PNG delle cornici. INKSCAPE = percorso di inkscape.com
cd "$(dirname "$0")" && uv run --no-project frames.py frames && cd frames &&
{ for f in *.svg; do echo "file-open:$f; export-filename:${f%.svg}.png; export-width:1024; export-do; file-close"; done; echo quit; } | "$INKSCAPE" --shell >/dev/null
