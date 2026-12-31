"""Dalle foto di Blender ai file del gioco (SPEC §7.2).

    uv run --with pillow blender/cards/finish.py <cartella PNG> <assets/cards/set_...> <numeri>

Scrive `083.webp` e, dalla Rara in su, `083_out.webp`: la stessa immagine con la sola creatura, che
nella carta passa sopra la cornice. Le rarità sono quelle del set base e dei livelli 1 e 2.
"""
import sys

from PIL import Image, ImageFilter

FIRST_RARE = 81
# dove sta la finestra dentro l'immagine (CardFace.ART_RECT dentro PICTURE_RECT)
WINDOW = (18 / 424, 26.5 / 593, 406 / 424, 566.5 / 593)

source, target, *numbers = sys.argv[1:]
for number in map(int, numbers):
    name = "%03d" % number
    picture = Image.open(f"{source}/{name}.png").convert("RGBA")
    picture.convert("RGB").save(f"{target}/{name}.webp", quality=88, method=6)
    if number < FIRST_RARE:
        continue
    # la maschera un po' allargata prende anche il contorno a inchiostro
    alpha = Image.open(f"{source}/{name}_mask.png").getchannel("A").filter(ImageFilter.MaxFilter(7))
    w, h = alpha.size
    outside = alpha.copy()
    outside.paste(0, tuple(round(v * (w, h)[i % 2]) for i, v in enumerate(WINDOW)))
    if not outside.getbbox():
        continue
    picture.putalpha(alpha)
    picture.save(f"{target}/{name}_out.webp", quality=88, method=6)
