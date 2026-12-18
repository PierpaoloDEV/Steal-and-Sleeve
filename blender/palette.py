"""La palette unica del gioco (SPEC §13): 8×8 quadratini da 32 px in un'immagine 256×256.

Ogni colore ha un nome `famiglia_indice` (per esempio `wood_3`); la riga 0 è in alto.
Per cambiare un colore si cambia qui e si rilancia `blender -b -P blender/make_palette.py`:
le UV puntano ai quadratini, non ai colori, quindi i modelli non vanno riesportati.
"""

CELL = 32
SIZE = CELL * 8

# Una riga per famiglia, dal più chiaro al più scuro.
FAMILIES = {
    "grey": ["ffffff", "dadada", "b4b4b4", "8c8c8c", "666666", "444444", "2a2a2a", "141414"],
    "wood": ["f3dfc1", "e0bd8e", "c9995f", "a9773f", "87592e", "664121", "472c17", "2e1c0e"],
    "warm": ["ffd0c2", "ff8a70", "e8483a", "b82a2a", "7e1c24", "ffb347", "f57f17", "c45a10"],
    "lime": ["fff3a3", "ffd93d", "e0b020", "a68a1a", "d8f09a", "a6d84a", "6da832", "3e7a22"],
    "teal": ["b8f0d0", "5fd39a", "2e9e6a", "1c6b47", "a8eef0", "4fd0d6", "2196a0", "135f68"],
    "blue": ["cfe6ff", "8ec1ff", "4c8df0", "2a5dc4", "1c3a8a", "13245a", "9ab0c8", "5a7290"],
    "violet": ["e7d4ff", "b98ef0", "8a5ad0", "5b3596", "ffc8e8", "ff7fc4", "d9438e", "92235e"],
    "skin": ["ffe0c8", "f2c09a", "d89a6e", "b0744a", "7a4a2c", "4a2c1a", "fff4d6", "1b1b2f"],
}
ROWS = list(FAMILIES)


def cell(name):
    """(colonna, riga) del colore `famiglia_indice`, con la riga 0 in alto."""
    family, index = name.rsplit("_", 1)
    return int(index), ROWS.index(family)


def uv(name):
    """UV del centro del quadratino: ogni faccia di quel colore punta qui."""
    column, row = cell(name)
    return (column + 0.5) / 8, 1 - (row + 0.5) / 8


def rgb(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))
