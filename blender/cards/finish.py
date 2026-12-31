"""Dalle foto di Blender ai file del gioco (SPEC §7.2).

    uv run --with pillow blender/cards/finish.py <cartella PNG> <assets/cards/set_...> <numeri>

Di solito lo chiama `make.py --save`.

Scrive `083.webp` e, dalla Rara in su, `083_out.webp`: la stessa immagine con la sola creatura, che
nella carta passa sopra la cornice. Da quale numero, dipende dal livello del set (`styles.py`).
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from styles import FIRST_RARE, OTHERS_FIRST_RARE, STYLES

# dove sta la finestra dentro l'immagine (CardFace.ART_RECT dentro PICTURE_RECT)
WINDOW = (18 / 424, 26.5 / 593, 406 / 424, 566.5 / 593)

PIXEL = (136, 190)
GRID = 34


def finished(picture, style):
    """Quello che ogni variante aggiunge a immagine finita: pixel, bagliore, foglio a quadretti."""
    rgb = picture.convert("RGB")
    if style == "pixel":
        small = rgb.resize(PIXEL, Image.BOX).quantize(44, Image.MEDIANCUT, kmeans=3, dither=Image.NONE).convert("RGB")
        return small.resize(rgb.size, Image.NEAREST)
    if style == "neon":
        lit = rgb.point(lambda v: max(0, v - 70) * 255 // 185)
        for radius in (5, 16):
            rgb = ImageChops.screen(rgb, lit.filter(ImageFilter.GaussianBlur(radius)))
        return rgb
    if style == "matita":
        paper = Image.new("RGB", rgb.size, "white")
        draw = ImageDraw.Draw(paper)
        for x in range(GRID // 2, rgb.width, GRID):
            draw.line((x, 0, x, rgb.height), "#b9d0ea", 2)
        for y in range(GRID // 2, rgb.height, GRID):
            draw.line((0, y, rgb.width, y), "#b9d0ea", 2)
        return ImageChops.multiply(rgb, paper)
    return rgb


source, target, *numbers = sys.argv[1:]
code = os.path.basename(os.path.normpath(target))[-3:].upper()
style = os.environ.get("CARD_STYLE") or STYLES[code]
for number in map(int, numbers):
    name = "%03d" % number
    picture = Image.open(f"{source}/{name}.png").convert("RGBA")
    drawn = finished(picture, style)
    drawn.save(f"{target}/{name}.webp", quality=88, method=6)
    if number < FIRST_RARE.get(code, OTHERS_FIRST_RARE):
        continue
    # attorno alla creatura si tiene solo l'inchiostro del contorno: lo sfondo farebbe un filo chiaro
    mask = Image.open(f"{source}/{name}_mask.png").getchannel("A")
    grey = picture.convert("L")
    ink = grey.point(lambda v: max(0, min(255, (v - 60) * 5 if style == "neon" else (110 - v) * 5)))
    alpha = ImageChops.lighter(mask.filter(ImageFilter.MinFilter(3)), ImageChops.darker(mask.filter(ImageFilter.MaxFilter(7)), ink))
    if style == "pixel":
        alpha = alpha.resize(PIXEL, Image.BOX).point(lambda v: 255 * (v > 110)).resize(alpha.size, Image.NEAREST)
    w, h = alpha.size
    outside = alpha.copy()
    outside.paste(0, tuple(round(v * (w, h)[i % 2]) for i, v in enumerate(WINDOW)))
    if not outside.getbbox():
        continue
    drawn.putalpha(alpha)
    drawn.save(f"{target}/{name}_out.webp", quality=88, method=6)
