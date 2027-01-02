"""La variante dell'inchiostro di ogni set, dal suo livello (SPEC §7.2, `CardSetData.STYLES`)."""

STYLES = {
    "CON": "classico", "UNI": "classico",
    "VER": "fumetto", "PAR": "fumetto",
    "ELE": "pixel", "OLT": "pixel",
    "SPA": "neon", "ABI": "neon",
    "DIV": "marmo", "NOB": "marmo",
    "SCA": "matita", "INV": "matita",
}

# il numero della prima Rara, che cambia col livello (`CardSetData.RARITY_COUNTS`)
FIRST_RARE = {"UNI": 1, "ELE": 80, "OLT": 80, "SPA": 77, "ABI": 77, "DIV": 73, "NOB": 73, "SCA": 77, "INV": 77}
OTHERS_FIRST_RARE = 81
