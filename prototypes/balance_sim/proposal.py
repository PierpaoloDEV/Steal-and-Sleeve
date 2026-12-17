"""La proposta: lo spec con le correzioni, e le prove che la confrontano.   python proposal.py <prova>"""
import sys
from sim import *

def cfg_prop(villa=60e6, lay=None, motorino=True):
    c = cfg_spec(); c['villa'] = villa
    c['sat'] = .01; c['cards_per_slot'] = 1; c['lay'] = lay or {5: .9, 6: .65}
    c['expand'][6] = 4e6
    c['shop_to'][5] = [100000*1.12**i for i in range(20)]; c['shop_to'][6] = [600000*1.08**i for i in range(20)]
    c['vehicles'][4] = (3000, 30, 200000, 5)
    if motorino: c['courier_s'] = [0, 75, 45, 20, 7.5, 10/3]
    def pr(k, i, v): c['U'][k][1][i] = (v, c['U'][k][1][i][1])
    for k, i, v in [('hands', 3, 2000), ('hands', 4, 10000), ('jacket', 5, 3000), ('jacket', 6, 15000), ('jacket', 7, 60000), ('gsil', 0, 30000), ('gsil', 1, 100000), ('gsil', 2, 250000),
                    ('vsil', 0, 25000), ('vsil', 1, 200000), ('vbox', 0, 50000), ('gsafe', 0, 10000), ('gsafe', 1, 150000), ('gboss', 0, 400000), ('grate', 2, 300000), ('mine', 4, 300000)]: pr(k, i, v)
    for i in range(8): pr('gang', 12+i, 50000*1.1**i)
    return c

def plateau(r):
    G = [h['G'] for h in r['hist']]; m = [sum(G[max(0, i-6):i+1])/len(G[max(0, i-6):i+1]) for i in range(len(G))]
    last = max(i for i in range(len(m)) if m[i] < .85*m[-1]); return len(G)-1-last, round((r['hist'][-1]['mins']-r['hist'][last]['mins'])/60, 1)

if __name__ == '__main__':
    w = sys.argv[1]; n = 3
    if w == 'spec': rs, _ = many('SPEC com\'è', cfg_spec(), 5); print(plateau(rs[0])); table(rs[0], 4)
    if w == 'v100': rs, _ = many('proposta, villa 100M', cfg_prop(100e6), n); print([plateau(r) for r in rs])
    if w == 'v60':
        rs, o = many('proposta, villa 60M', cfg_prop(), 5); print([plateau(r) for r in rs]); show('', dict(miles=o), KEYS[:7]); show('', dict(miles=o), KEYS[7:13]); show('', dict(miles=o), KEYS[13:]); table(rs[0], 4)
    if w == 'fast': rs, _ = many('villa 100M, nastri express doppi', cfg_prop(100e6, lay={5: 1, 6: 1}), n); print([plateau(r) for r in rs])
    if w in ('corsa', 'normale', 'completo'): many('proposta, stile '+w, cfg_prop(), n, style=w)
    if w in ('bravo', 'scarso'): many('proposta, '+w, cfg_prop(), n, prof=w)
    if w == 'buy': rs, _ = many('proposta, chi compra', cfg_prop(), n, buyer=True, maxday=300); table(rs[0], 15)
    if w == 'buyspec': many('spec, chi compra', cfg_spec(), n, buyer=True, maxday=300)
    if w == 'roi':
        c = cfg_prop(); r = run(c, seed=1); S = dict(r['snaps']); S[6] = r['s']
        for rb in (3, 4, 5, 6):
            s = S[rb]; i0, _ = income(s); rows = []
            for k, (vals, pr) in c['U'].items():
                i = s.lv[k]; own = i and pr[i-1][1] == rb
                if not own and not (i < len(pr) and pr[i][1] <= rb): continue
                m = s.clone(); m.lv[k] += -1 if own else 1; d = abs(income(m)[0]-i0); cost = pr[i-1 if own else i][0]
                rows.append((cost/d if d > 1 else 9999, k if own else f'({k})', i if own else i+1, cost, d))
            print(f'== fine retrobottega {rb}: {i0:,.0f} €/g  ', '  '.join(f'{k}{l}:{p:.0f}g' for p, k, l, _, d in sorted(rows)))
    if w.startswith('shelf'):
        c = cfg_prop(); c['shelf'] = float(w[5:])
        rs, o = many(f"chi compra, scaffale intero a {c['shelf']:.0f}", c, n, buyer=True, maxday=300); print([r['miles'].get('scaffale intero') for r in rs]); table(rs[0], 12)
