"""Conto a mano: i macchinari della fase ci stanno nel retrobottega, con i nastri che servono davvero?"""
import math
def fit(name, free, arms, armrate, lines, run, belt=8, sort=True, dups=2):
    pk = arms*armrate/60; cards = 5*pk; lc = lines*24
    inp = math.ceil(pk/belt); out = math.ceil(cards/belt) + math.ceil(lc/belt)
    cells = arms*4 + lines*15 + inp*(run+2) + out*(run + 2 + (4 if sort else 0)) + dups*6 + 1
    print(f'{name:30s} carte/s {cards+lc:5.0f}  nastri in {inp:2d} out {out:2d}  celle {cells:4d} su {free}  {"ci sta" if cells <= free else "NON ci sta"}  bustine/min {60*(pk+lines*24/5):.0f}')
for run in (4, 8, 12):
    print('lunghezza media di una linea:', run, 'celle')
    fit('liv 5, 12 bracci Mk1', 217, 12, 25, 0, run); fit('liv 5, 12 bracci Mk2', 217, 12, 40, 0, run); fit('liv 5, 12 bracci Mk3', 217, 12, 60, 0, run)
    fit('liv 6, 4 linee', 334, 0, 60, 4, run, dups=3); fit('liv 6, 4 linee + 7 bracci', 334, 7, 60, 4, run, dups=3); fit('liv 6, 4 linee + 15 bracci', 334, 15, 60, 4, run, dups=3)
