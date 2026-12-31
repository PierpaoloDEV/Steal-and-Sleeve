"""Esporta i manifesti di `manifesti.svg` nei PNG che le scene appendono ai muri (`ink_kit.poster`).

    uv run --no-project blender/cards/posters/export.py <percorso di inkscape>

Ogni manifesto è un gruppo con il suo nome; il ritaglio è il rettangolo "<nome>_carta". Niente parole:
le carte sono le stesse in tutte le lingue.
"""
import pathlib
import re
import subprocess
import sys

here = pathlib.Path(__file__).parent
source = here / "manifesti.svg"
found = subprocess.run([sys.argv[1], str(source), "--query-all"], capture_output=True, text=True, check=True).stdout
actions = ""
for name, x, y, w, h in re.findall(r"^(\w+)_carta,([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)", found, re.M):
    x, y, w, h = map(float, (x, y, w, h))
    actions += f"export-filename:{(here / name).as_posix()}.png;export-area:{x:g}:{y:g}:{x + w:g}:{y + h:g};export-width:{round(w * 2)};export-do;"
subprocess.run([sys.argv[1], str(source), "--actions=" + actions], check=True)
