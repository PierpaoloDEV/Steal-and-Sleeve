"""Simulatore USA E GETTA del bilanciamento della prima città di Steal&Sleeve.
Valori attesi, un giorno alla volta, con un giocatore che compra ciò che si ripaga prima.
Le voci segnate STIMA non sono nello spec: sono ipotesi da sostituire con misure vere.
    python sim.py            -> tutti i profili e le prove
"""
import math, random, copy, sys
PI = math.pi; PP = 1.

# ---------------------------------------------------------------- bustine (§7.2)
BASE = dict(C=.05, U=.25, R=1.5, UR=8., S=40., L=250.)
CNT = dict(C=3+.76, U=.205+.60, R=.03+.28, UR=.004+.09, S=.0008+.027, L=.0002+.003)
GOLD = dict(UR=5*.75, S=5*.225, L=5*.025)
CNT = {r: .999*CNT[r] + .001*GOLD.get(r, 0) for r in CNT}
VAR = {r: 1.04*1.004*(1.10 if r in 'SL' else 1) for r in CNT}     # olografica, errore, full art
CARD = {r: BASE[r]*VAR[r] for r in CNT}                            # valore medio di una carta
PV = {r: CNT[r]*CARD[r] for r in CNT}                              # € per bustina, per rarità
PACK = sum(PV.values())
RARS = ['L', 'S', 'UR', 'R', 'U', 'C']
PER_SET = dict(C=45, U=32, R=22, UR=10, S=8, L=4)

# ---------------------------------------------------------------- negozi (§3.7, §7.1)
AREA = {1: 64, 2: 100, 3: 168, 4: 252, 5: 432, 6: 768}
MULT = {1: 1, 2: 2.5, 3: 6, 4: 15, 5: 40, 6: 40}

def cfg_spec():
    """Regole e prezzi come nello spec; dove lo spec non ha un prezzo, una prima ipotesi."""
    c = dict(
        PACKS={1: 40, 2: 80, 3: 150, 4: 400, 5: 800, 6: 1600}, BOXES={1: 0, 2: 1, 3: 2, 4: 5, 5: 10, 6: 20},
        FAIR=(2500, 40, 100, 1200), MAXSHOPS=[0, 2, 4, 6, 8, 14, 20],
        cards_per_slot=10, sat=0.0, villa=100e6,
        expand={2: 100, 3: 500, 4: 15000, 5: 90000, 6: 750000},
        shop_to={2: [60, 150, 150, 300, 400, 500, 700, 900] + [1500]*12,
                 3: [500, 1000, 1800, 2500, 3500, 5000, 6000, 7000] + [9000]*12,
                 4: [8000*1.15**i for i in range(20)],
                 5: [60000*1.12**i for i in range(20)],
                 6: [400000*1.08**i for i in range(20)]},
        new_shop=[0, 0, 150, 300, 800, 1200, 4000, 6000] + [15000*1.2**i for i in range(6)] + [100000*1.15**i for i in range(6)],
        vehicles=[(40, 30, 0, 1), (120, 30, 400, 2), (400, 40, 2500, 3), (1200, 50, 30000, 4),
                  (3000, 20, 200000, 5), (10000, 8, 1.5e6, 6), (40000, 5, 12e6, 6)],
        arm=8000, line=120000, dup=40000, nstations=[0, 0, 2, 4, 7, 12, 15], nlines=4, ndup=[0, 0, 0, 0, 1, 2, 3],
        fair=1e6)
    # id: (valori per livello partendo da quello base, [(prezzo, retrobottega richiesto)...])
    c['U'] = dict(
        jacket=([4, 6, 8, 10, 12, 14, 16, 18, 20], [(35, 1), (90, 2), (180, 2), (600, 3), (1200, 3), (6000, 4), (30000, 5), (150000, 6)]),
        hands=([.8*.85**i for i in range(6)], [(45, 1), (100, 2), (500, 3), (5000, 4), (25000, 5)]),
        shoes=([1, 1.15, 1.3, 1.5, 1.75, 2.], [(50, 1), (150, 2), (1500, 3), (8000, 4), (40000, 5)]),
        gloves=([0, 3, 5, 8], [(130, 1), (350, 2), (6000, 4)]),
        alarm=([4+.5*i for i in range(13)], [(120, 2), (200, 2), (800, 3), (1200, 3), (5000, 4), (8000, 4), (40000, 5), (60000, 5),
                                            (250000, 6), (350000, 6), (500000, 6), (700000, 6)]),
        vac=([0, 1.5, 2.5, 4, 6, 9], [(600, 3), (2500, 3), (30000, 4), (150000, 5), (800000, 6)]),
        vpow=([2, 4, 8, 15], [(3000, 3), (60000, 4), (400000, 5)]),
        vbag=([10, 25, 60, 150, 400], [(1200, 3), (25000, 4), (120000, 5), (700000, 6)]),
        vsil=([0, 1, 2], [(50000, 4), (500000, 6)]),
        vbox=([0, 1], [(100000, 4)]),
        gren=([0, 3, 5, 8, 12, 18], [(12000, 4), (40000, 4), (150000, 4), (600000, 5), (2.5e6, 6)]),
        gcar=([1, 2, 3, 5, 8, 12], [(30000, 4), (120000, 4), (500000, 5), (2e6, 6), (6e6, 6)]),
        gsuck=([0, 1], [(250000, 5)]),
        gsil=([1, .75, .5, .2, 0], [(60000, 4), (200000, 5), (450000, 5), (1e6, 6)]),
        gang=(list(range(21)), [(1500, 3), (2500, 3)] + [(4000*1.35**i, 4) for i in range(4)] + [(20000*1.2**i, 5) for i in range(6)] + [(100000*1.15**i, 6) for i in range(8)]),
        grate=([3, 6, 10, 15], [(20000, 4), (120000, 5), (800000, 6)]),
        gsafe=([.2, .1, .05], [(15000, 4), (400000, 6)]),
        gboss=([0, 1], [(1.5e6, 6)]),
        courier=([0, 1, 2, 3, 4, 5], [(1000, 3), (3000, 3), (20000, 4), (120000, 5), (600000, 6)]),
        sbust=([0, 1, 2, 3, 4, 5, 6, 7], [(260, 2), (200, 2), (500, 3), (900, 3), (1600, 4), (2600, 4), (4000, 4)]),
        sbsp=([4, 6, 8, 11, 15], [(200, 2), (800, 3), (2000, 3), (8000, 4)]),
        mago=([2.5, 1.8, .9, .45, .25], [(100, 2), (2500, 3), (12000, 4), (60000, 5)]),
        kit4=([0, 1], [(18000, 4)]),
        armk=([25, 40, 60], [(100000, 5), (250000, 5)]),
        dprob=([.2, .3, .4, .5, .6, .7], [(15000, 4), (30000, 4), (90000, 5), (200000, 5), (900000, 6)]),
        dqual=([.4, .5, .6, .7], [(20000, 4), (40000, 4), (900000, 6)]),
        dspeed=([6, 15, 30], [(80000, 5), (500000, 6)]),
        contacts=([0, .05, .1, .15, .2], [(1000, 3), (20000, 4), (150000, 5), (1.2e6, 6)]),
        mine=([0, 1, 2, 3, 4, 5], [(200, 2), (1200, 3), (15000, 4), (120000, 5), (1e6, 6)]),
        grim=([0, 1], [(1000, 3)]),
    )
    return c

MINE = [(0, 0), (2, 3), (4, 6), (6, 10), (8, 15), (12, 20)]
COMFORT = [0, 0, 900, 6000, 60000, 400000, 3e6]        # STIMA: cose comode che non aumentano l'incasso
PROF = dict(                                            # STIMA: bravura
    tipico=dict(look=4.7, duty=1.0, caught=.12),
    bravo=dict(look=3.6, duty=1.15, caught=.04),
    scarso=dict(look=6.5, duty=.75, caught=.3))
DUTY = {1: .85, 2: .85, 3: .75, 4: .68, 5: .60, 6: .55}  # quota del tempo in cui si può aspirare (liv. 3 dal prototipo)

class State:
    def __init__(s, cfg, prof='tipico'):
        s.c = cfg; s.p = PROF[prof]; s.lv = {k: 0 for k in cfg['U']}
        s.rb = 1; s.shops = [1, 1]; s.veh = 0; s.arms = 0; s.lines = 0; s.dups = 0; s.fair = 0; s.comfort = 0.
        s.buyer = False; s.parl = 0; s.cart = 0; s.shelf = 0
    def v(s, k): return s.c['U'][k][0][s.lv[k]]
    def clone(s):
        n = copy.copy(s); n.lv = dict(s.lv); n.shops = list(s.shops); return n

def dist(i):  # STIMA: metri dal tuo negozio, due lati della strada; oltre 8 nelle nuove vie
    return 45 + 14*(i//2) if i < 8 else 110 + 10*((i-8)//2)

def stock(s, fair_day=False):
    c = s.c; lv = sorted(s.shops, reverse=True); out = []
    present = sorted(set(MULT[l] for l in lv) | {1})
    for i, l in enumerate(lv):
        old = [m for m in present if m < MULT[l]] or [1]
        om = sum(old)/len(old)
        mix = MULT[l] if l == 1 else .8*MULT[l] + .2*om
        out.append(dict(l=l, n=float(c['PACKS'][l]), b=float(c['BOXES'][l]), m=MULT[l], mix=mix, d=dist(i), a=AREA[l]))
    if fair_day:
        p, b, m, a = c['FAIR']; out.append(dict(l=6, n=float(p), b=float(b), m=m, mix=m, d=120, a=a))
    return out

def steal(s, fair_day=False, mul=1.):
    """-> ({moltiplicatore: bustine}, dettaglio)"""
    sh = stock(s, fair_day); T = s.v('alarm'); got = {}; det = dict(hand=0, vac=0, gren=0, gang=0)
    tot0 = sum(x['n']+12*x['b'] for x in sh)
    def take(x, n, b, kind, hand=False):
        n = min(n, x['n']); b = min(b, x['b']); x['n'] -= n; x['b'] -= b
        if n: got[x['m'] if hand else x['mix']] = got.get(x['m'] if hand else x['mix'], 0) + n
        if b: got[x['m']] = got.get(x['m'], 0) + 12*b
        det[kind] += n + 12*b
    speed = 5*s.v('shoes'); cf = .1*min(1, s.comfort/max(1, sum(COMFORT[:s.rb+1])))
    # Banda: ladri sparsi a caso nei negozi
    g = s.v('gang')
    if g:
        per = g*s.v('grate')*T*(1-s.v('gsafe'))*mul/len(sh)
        for x in sh:
            take(x, min(per, x['n']), 0, 'gang')
            if s.v('gboss'): take(x, x['n']*(1-(1-28/x['a'])**(g/len(sh))), 0, 'gang')
    t = T*60*.96
    # Granate: prima i negozi dove rendono di più
    r = s.v('gren')
    if r:
        cov = lambda x: min(1, PI*r*r/x['a'])
        for x in sorted(sh, key=lambda x: -(x['n']*x['mix'])*cov(x))[:s.v('gcar')]:
            take(x, x['n']*cov(x), x['b']*cov(x) if s.v('gsuck') else 0, 'gren')
            h = s.v('gsil'); t -= 8 + 60/speed + 15*h            # STIMA: lancio, spostamento, fuga
            if h: x['n'] *= 1-.12*h                                # preso dalla sirena: negozio chiuso
    # Aspiratore, mani e box: ogni giro va dove rende di più al secondo
    pockets = s.v('jacket'); R = s.v('vac'); cap = pockets + (s.v('vbag') if R else 0)
    look = s.p['look']*(1-cf)*(1 - .07*s.lv['gloves']); hand_t = s.v('hands') + look
    cour = s.lv['courier']; rt = s.c.get('courier_s', [0, 40, 25, 20, 7.5, 10/3])[cour]
    closed = 1 - s.p['caught']*.5
    while t > 5:
        best = None
        for x in sh:
            walk = 2*x['d']/speed + 2
            un = lambda work: min(walk, max(6, rt-work)) if cour else walk
            opts = []
            if x['n'] >= 1:
                n = min(pockets, x['n']); w = n*hand_t*(1+.12*(x['l']-1)); opts.append((n*x['m'], w+un(w), n, 0, 'hand', True))
                if R and x['n'] > .08*s.c['PACKS'][x['l']]:
                    n = min(cap, x['n']*.92); dens = 2*x['n']/x['a']*PI*R*R/6     # bustine in un cono, scaffali = metà del pavimento
                    rate = dens/(dens/s.v('vpow') + R/3.0) if dens > .5 else .3
                    du = min(.95, DUTY[x['l']]*s.p['duty']*(1+cf)*(1+.06*s.v('vsil')))
                    w = n/(rate*du); opts.append((n*x['mix'], w+un(w), n, 0, 'vac', False))
                    if s.v('vbox') and x['b'] >= 1:
                        b = min(x['b'], cap//5); w = 10+3*b/.7; opts.append((b*12*x['m'], w+un(w), 0, b, 'vac', False))
            if x['b'] >= 1:
                w = (22 if s.v('grim') else 55)*(1+.15*(x['l']-2)); opts.append((12*x['m'], w+1.35*walk, 0, 1, 'hand', True))
            for o in opts:
                q = o[0]/o[1]
                if best is None or q > best[0]: best = (q, o, x)
        if best is None: break
        _, o, x = best; f = min(1, t/o[1]); t -= o[1]
        take(x, o[2]*f*closed*mul, o[3]*f*closed*mul, o[4], o[5])
        if closed < 1: x['n'] = max(0, x['n']-o[2]*f*(1-closed)*.5)
    det['tot'] = sum(got.values()); det['stock'] = tot0
    return got, det

def purchase(s, cash):
    """Chi compra: box prima, poi bustine, finché ha soldi e tempo."""
    sh = stock(s); T = s.v('alarm'); got = {}; spent = 0; t = T*60*.96; speed = 5*s.v('shoes'); dq = 1-.1*s.parl
    room = machine_rate(s)*.92*(T+1.5) + [0, 3, 3, 3, 2.5, 1.5, 1][s.rb]*60/s.v('mago')      # non compra più di quanto riesce ad aprire
    batch = s.c.get('cart_size', [10]*7)[s.rb] if s.cart else 1      # crescita del Carrello: segue il retrobottega (gratis nel modello)
    while t > 5 and cash > 0 and room >= 1:
        best = None
        for x in sh:
            walk = 2*x['d']/speed+2
            for kind, av, price, packs, pick in (('b', x['b'], 40*PP*x['m']*dq, 12, 5), ('n', x['n'], 4*PP*x['m']*dq, 1, 1.5)):
                q = min(batch, int(av), int(cash/price))
                if kind == 'n': q = min(q, s.v('jacket')) if not s.cart else q
                if not s.shelf: q = min(q, max(1, int(room/packs)))
                if q < 1: continue
                net = q*(packs*PACK*x['m']-price); tm = q*pick+12+walk
                if s.shelf: q = min(int(av), int(cash/price), max(1, int(room/packs))); net = q*(packs*PACK*x['m']-price); tm = 25+walk/2     # scaffale intero, consegnato allo Scivolo
                if net > 0 and (best is None or net/tm > best[0]): best = (net/tm, kind, q, price, packs, tm, x)
        if not best: break
        _, kind, q, price, packs, tm, x = best; t -= tm; room -= q*packs
        x[kind] -= q; cash -= q*price; spent += q*price; got[x['m']] = got.get(x['m'], 0)+q*packs
    return got, spent

def machine_rate(s):
    st = s.c['nstations'][s.rb]; arms = min(s.arms, st); desks = min(s.lv['sbust'], st-arms)
    return (desks*s.v('sbsp') + arms*s.v('armk') + s.lines*290)*s.c.get('lay', {}).get(s.rb, 1)

def sat_factor(k, a):
    """Prezzo medio di k copie uguali, ognuna -a% rispetto alla precedente, minimo 40%."""
    if a <= 0 or k <= 1: return 1.
    n = int((1-.4)/a); k = int(round(k))
    if k <= n: return 1 - a*(k-1)/2
    return (n*(1-a*(n-1)/2) + (k-n)*.4)/k

def sell(s, dep, T, rng=None):
    """Apre e vende. dep: {mult: bustine}. -> (incasso, dettaglio, deposito rimasto, minuti di sera)"""
    c = s.c; budget = [0, 3, 3, 3, 2.5, 1.5, 1][s.rb]; mgmt = [0, 1, 1.3, 1.6, 1.6, 1.5, 1.5][s.rb] - .4*s.lv['kit4']
    mr = machine_rate(s); total = sum(dep.values())
    auto = min(total, mr*.92*(T+mgmt+budget*.5)); rest = total-auto
    man = min(rest, budget*60/s.v('mago')); eve = mgmt + man*s.v('mago')/60
    cap = auto+man; opened = {}; left = {}; q = cap
    for m in sorted(dep, reverse=True):
        o = min(q, dep[m]); opened[m] = o; q -= o; left[m] = dep[m]-o
    # magazzino: si tiene fino a mezza giornata di lavoro, il resto si vende sigillato
    keep = .5*cap; sealed = 0.; newdep = {}
    for m in sorted(left, reverse=True):
        k = min(keep, left[m]); keep -= k; newdep[m] = k; sealed += (left[m]-k)*m*1.6
    cls = []
    for m, n in opened.items():
        for r in RARS:
            x = n*CNT[r]
            if rng and r in ('L', 'S', 'UR', 'R'):
                x = (sum(rng.random() < x/40 for _ in range(40)) if x < 12 else max(0, rng.gauss(x, math.sqrt(x))))
            if x: cls.append([CARD[r]*m, x, r, m])
    cls.sort(reverse=True); raw = sum(v*x for v, x, _, _ in cls)
    minutes = T + eve
    # saturazione
    if c['sat']:
        for k in cls:
            copies = k[1]/(PER_SET[k[2]]*2); k[0] *= sat_factor(copies, c['sat'])
    sat = sum(k[0]*k[1] for k in cls)
    # duplicatore: carte più care per prime, limitato dalla velocità
    dupcap = s.dups*s.v('dspeed')*minutes; dq = dupcap; dupv = 0
    for v, x, r, m in cls:
        if r not in ('L', 'S', 'UR', 'R'): continue
        z = min(dq, x); dq -= z; dupv += z*v*s.v('dprob')*s.v('dqual')*(1/1.1 if r in 'SL' else 1)/1.04
    whole = 1+s.v('contacts')
    # clienti: 2 carte l'uno, dagli espositori riempiti con le più care
    exp, cpm = MINE[s.lv['mine']]; N = cpm*T*2*(1.04 if s.lv['mine'] >= 2 else 1)
    # pescano a caso tra le esposte: senza Alimentatore ci sono solo le 20 per espositore messe la sera
    E = exp*20 if not s.lv['kit4'] else N + exp*20; fr = min(1, N/E) if E else 0
    paym = 1.3 + (.07 if s.lv['mine'] >= 4 else 0); cli = 0; clicost = 0; z = E; wal = c.get('wallet', [1e18]*6)[s.lv['mine']]
    for v, x, r, m in cls:
        if v > wal: continue
        y = min(z, x); z -= y; y *= fr; cli += y*v*paym; clicost += y*v
        if z <= 0: break
    # asta: 1 ogni ~14 giorni, ×3,5 sulla carta più cara rimasta (STIMA: resta 1 volta su 2)
    auc = 0
    if s.lv['mine'] and cls:
        for v, x, r, m in cls:
            if r in ('UR', 'S', 'L') and x >= .5: auc = v*2.5*.5/14; break
    gross = (sat-clicost+dupv)*whole + cli + sealed*whole + auc
    # veicolo
    slots, trip, _, _ = c['vehicles'][s.veh]
    used = sum(opened.values())*5/c['cards_per_slot'] + (sealed/1.6/max(1, max(dep or [1])))
    vcap = slots*(minutes if s.lv['kit4'] else eve+1)*60/trip
    lim = min(1, vcap/used) if used else 1
    if lim < 1: gross *= lim
    n_ur = sum(opened.values())*(CNT['UR']+CNT['S']+CNT['L'])
    return gross, dict(opened=sum(opened.values()), sealed=sealed*whole, cli=cli, clix=cli-clicost*whole, dup=dupv*whole, auc=auc, raw=raw, satloss=1-sat/raw if raw else 0,
                       dupcov=min(1, dupcap/n_ur) if n_ur else 0, veh=used/vcap if vcap else 0, copies=n_ur/30), newdep, eve

def income(s, cash=1e18):
    """Incasso a regime, usato per decidere gli acquisti."""
    if s.buyer:
        g, sp = purchase(s, cash); T = s.v('alarm'); G, d, left, eve = sell(s, g, T)
        G += sum(n*m*PACK*.8 for m, n in left.items())
        return G-sp, T+eve
    g, _ = steal(s); T = s.v('alarm'); G, d, left, eve = sell(s, g, T)
    G += sum(n*m*1.6 for m, n in left.items())
    if s.fair:
        g2, _ = steal(s, True); G2, _, l2, _ = sell(s, g2, T); G2 += sum(n*m*1.6 for m, n in l2.items()); G += (G2-G)/7
    return G, T+eve

def up(s, k, n=1):
    """Compra n livelli di k. -> (prezzo, stato) o None se non si può"""
    pr = s.c['U'][k][1]; i = s.lv[k]; tot = 0; t = s.clone()
    for j in range(i, i+n):
        if j >= len(pr) or pr[j][1] > s.rb: return None
        tot += pr[j][0]
    t.lv[k] = i+n; return tot, t

def shop_up(s, frm, to):
    """Porta un negozio da frm (0 = da costruire) a to."""
    t = s.clone(); cost = 0
    if frm == 0:
        if len(s.shops) >= s.c['MAXSHOPS'][s.rb]: return None
        cost += s.c['new_shop'][len(s.shops)]; t.shops.append(1); frm = 1
    if frm not in t.shops: return None
    for L in range(frm+1, to+1):
        cost += s.c['shop_to'][L][sum(x >= L for x in t.shops)]; t.shops.remove(L-1); t.shops.append(L)
    return cost, t

STEAL_ONLY = {'hands', 'gloves', 'vac', 'vpow', 'vbag', 'vsil', 'vbox', 'gren', 'gcar', 'gsuck', 'gsil', 'gang', 'grate', 'gsafe', 'gboss', 'courier', 'grim'}
NEED = dict(vpow='vac', vbag='vac', vsil='vac', vbox='vac', gcar='gren', gsuck='gren', gsil='gren', grate='gang', gsafe='gang', gboss='gang')

def candidates(s):
    """(nome, prezzo, stato dopo). Comprende pacchetti di più acquisti che hanno senso insieme."""
    c = s.c; out = []
    def add(name, r):
        if r: out.append((name, r[0], r[1]))
    def seq(name, *steps):
        cost = 0; t = s
        for k, n in steps:
            if n == 0: continue
            r = up(t, k, n)
            if not r: return
            cost += r[0]; t = r[1]
        if t is not s: out.append((name, cost, t))
    for k in c['U']:
        if s.buyer and k in STEAL_ONLY: continue
        if k in NEED and not s.lv[NEED[k]]: continue
        if k in ('dprob', 'dqual', 'dspeed') and not s.dups: continue
        if k == 'armk' and not s.arms: continue
        add(k, up(s, k))
    if not s.buyer and s.rb >= 3:
        seq('vac', ('vac', 1), ('vpow', 1), ('vbag', 1)); seq('vac', ('vac', 2), ('vpow', 1), ('vbag', 1)); seq('vac', ('vac', 1), ('vbag', 1))
        seq('gang', ('gang', 1), ('grate', 1)); seq('gang', ('gang', 3)); seq('gang', ('gang', 3), ('grate', 1))
        if s.rb >= 4:
            for i in range(0, 6):
                for j in range(0, 5):
                    if i+j > 1: seq('gren', ('gren', i), ('gcar', j))
    for L in range(1, s.rb+1):
        for f in range(0, L):
            r = shop_up(s, f, L)
            if r and not (f and f+1 < L and f != min(s.shops)): add('negozio nuovo' if L == 1 else f'negozio liv {L}', r)
    if s.rb >= 4 and s.lv['kit4'] and s.dups < c['ndup'][s.rb]:
        n = s.clone(); n.dups += 1; out.append(('duplicatore', c['dup'], n))
        for i, j in ((1, 1), (2, 1), (2, 2)):
            t = up(n, 'dprob', i); u = t and up(t[1], 'dqual', j)
            if u: out.append(('duplicatore', c['dup']+t[0]+u[0], u[1]))
    if s.rb >= 5 and s.arms < c['nstations'][s.rb]:
        for q in (1, 4, 8):
            if s.arms+q <= c['nstations'][s.rb]:
                n = s.clone(); n.arms += q; pr = q*(c['arm']+3000)          # con nastri express e quota smistatori
                if not n.lv['kit4']: r = up(n, 'kit4'); pr += r[0]; n = r[1]
                out.append(('braccio', pr, n))
    if s.rb >= 6 and s.lines < c['nlines']:
        n = s.clone(); n.lines += 1; out.append(('linea', c['line']+15000, n))
    if s.veh+1 < len(c['vehicles']) and c['vehicles'][s.veh+1][3] <= s.rb:
        n = s.clone(); n.veh += 1; out.append(('veicolo', c['vehicles'][s.veh+1][2], n))
    if s.rb >= 6 and not s.fair and not s.buyer:
        n = s.clone(); n.fair = 1; out.append(('fiera', c['fair'], n))
    if s.buyer:
        if s.rb >= 4 and not s.shelf and 'shelf' in c: n = s.clone(); n.shelf = 1; out.append(('scaffale intero', c['shelf'], n))
        if s.parl < 3: n = s.clone(); n.parl += 1; out.append(('parlantina', [100, 250, 600][s.parl], n))
        if not s.cart: n = s.clone(); n.cart = 1; out.append(('carrello', 150, n))
    return out

def share(s):
    own = av = 0
    for k, (_, pr) in s.c['U'].items():
        if s.buyer and k in STEAL_ONLY: continue
        if k in NEED and not s.c['U'][NEED[k]][1]: continue
        av += sum(r <= s.rb for _, r in pr); own += s.lv[k]
    return own/av

def run(cfg, prof='tipico', style='tipico', seed=None, maxday=400, buyer=False, log=None):
    """style: normale (compra ciò che si ripaga in fretta), corsa (solo espansioni), completo (compra quasi tutto)"""
    rng = random.Random(seed) if seed is not None else None
    s = State(cfg, prof); cash = 0.; dep = {}; mins = 0.; total = 0.; hist = []; H, X = dict(normale=(6, 4), corsa=(2, .7), completo=(14, 10), tipico=(8, 4))[style]; SHARE = dict(tipico=.9, completo=.95).get(style, 0); miles = {}
    comf = 0.; buys = []; snaps = {}
    for day in range(1, maxday+1):
        if buyer and not s.buyer and s.rb >= 2 and cash >= 290:
            s.buyer = True; s.cart = 1; s.parl = 1; cash -= 250; miles['inizia a comprare'] = (day, mins)
        T = s.v('alarm'); fd = bool(s.fair and day % 7 == 0)
        noise = math.exp(rng.gauss(0, .15)) if rng else 1.
        if s.buyer and cash >= 40:
            g, sp = purchase(s, cash); cash -= sp; det = dict(tot=sum(g.values()), stock=0, hand=0, vac=0, gren=0, gang=0)
        else: g, det = steal(s, fd, noise); sp = 0
        for m, n in g.items(): dep[m] = dep.get(m, 0)+n
        G, d, dep, eve = sell(s, dep, T, rng)
        if day == 1: G += 40
        cash += G; total += G; mins += T+.5+eve
        tax = min(.12*G, sum(COMFORT[:s.rb+1])-s.comfort); s.comfort += max(0, tax); cash -= max(0, tax)
        hist.append(dict(day=day, rb=s.rb, T=T, eve=eve, G=G-sp, cash=cash, mins=mins, stolen=det['tot'], stock=det['stock'], **{k: det[k] for k in ('hand', 'vac', 'gren', 'gang')}, **d))
        bought = []; real = cash
        if s.buyer: cash = max(0, cash - min(cash*.5, purchase(s, cash)[1]))
        reserve = real-cash
        for _ in range(60):
            inc0, cyc = income(s, real); cands = []
            for name, price, n in candidates(s):
                i1, c1 = income(n, real); util = (i1-inc0) + .5*inc0/cyc*max(0, (cyc-c1) if name != 'alarm' else 0)
                cands.append((price/util if util > 1e-6 else 1e9, name, price, n))
            cands.sort(key=lambda z: z[0])
            goal = cfg['expand'].get(s.rb+1) if s.rb < 6 else cfg['villa']
            h = max(H, .35*(goal-cash)/max(1, inc0)) if s.rb < 6 else max(0, min(60 if style != 'corsa' else 60, .8*(goal-cash)/max(1, inc0)))
            good = [z for z in cands if z[0] <= h]
            curious = False
            if s.rb < 6 and SHARE and share(s) < SHARE:      # il giocatore tipico prova quasi tutto il gruppo prima di espandere
                curious = cash < 3*goal; good = [z for z in cands if z[0] <= h or (z[1] in s.c['U'] and z[2] < .6*goal+3*inc0)]
            if s.rb < 6 and cash >= goal and not curious and not (good and good[0][2] <= cash and good[0][0] < X):
                cash -= goal; snaps[s.rb] = s.clone(); s.rb += 1; miles[f'retro {s.rb}'] = (day, mins); bought.append(f'RETRO {s.rb}'); continue
            pick = next((z for z in good if z[2] <= cash), None)
            if pick is None: break
            # meglio aspettare il pezzo migliore se arriva entro 2 giorni e si ripaga il doppio più in fretta
            b = good[0]
            if b[2] > cash and b[2] < cash+3*inc0 and pick[0] > 1.5*b[0]: break
            cash -= pick[2]; s = pick[3]; bought.append(pick[1]); miles.setdefault(pick[1], (day, mins))
        cash += reserve; buys.append((day, bought))
        if s.rb == 6 and cash >= cfg['villa']:
            miles['villa'] = (day, mins); break
    return dict(miles=miles, hist=hist, buys=buys, s=s, total=total, snaps=snaps)

KEYS = ['negozio liv 2', 'retro 2', 'sbust', 'retro 3', 'vac', 'negozio liv 3', 'retro 4', 'kit4', 'gren', 'duplicatore', 'negozio liv 4',
        'retro 5', 'braccio', 'negozio liv 5', 'retro 6', 'linea', 'negozio liv 6', 'fiera', 'villa']
TARGET = {'retro 2': .67, 'retro 3': 1.67, 'retro 4': 3.2, 'retro 5': 6.2, 'retro 6': 10.2, 'villa': 16.7}

def show(tag, r, keys=('retro 2', 'retro 3', 'retro 4', 'retro 5', 'retro 6', 'villa')):
    print(f'{tag:34s}', '  '.join(f"{k} g{r['miles'][k][0]:<3d} {r['miles'][k][1]/60:4.1f}h" if k in r['miles'] else f'{k}  ---     ' for k in keys))

def table(r, step=5):
    print('gg rb   T  sera  scorta rubate (mano  asp  gran banda) aperte   incasso  clienti dup% copertura veicolo  cassa')
    for h in r['hist']:
        if h['day'] % step == 1 or h is r['hist'][-1]:
            print(f"{h['day']:3d} {h['rb']} {h['T']:4.1f} {h['eve']:4.1f} {h['stock']:7.0f} {h['stolen']:6.0f} ({h['hand']:4.0f} {h['vac']:5.0f} {h['gren']:5.0f} {h['gang']:4.0f}) {h['opened']:6.0f} {h['G']:10.0f} {100*h['cli']/max(1,h['G']):4.0f}/{100*h['clix']/max(1,h['G']):2.0f}% {100*h['dup']/max(1,h['G']):4.0f}% {100*h['dupcov']:6.0f}% {100*h['veh']:6.1f}% {h['cash']:12.0f}")

def med(v): v = sorted(v); return v[len(v)//2]

def many(tag, cfg, n=15, **k):
    """Mediana di n partite con fortuna diversa"""
    rs = [run(cfg, seed=i, **k) for i in range(n)]; out = {}
    for key in KEYS:
        z = [r['miles'].get(key, (999, 99999)) for r in rs]
        out[key] = (med([a for a, _ in z]), med([b for _, b in z]))
    lo, hi = min(r['miles'].get('villa', (999, 0))[0] for r in rs), max(r['miles'].get('villa', (999, 0))[0] for r in rs)
    show(tag, dict(miles=out)); print(f'{"":34s} villa tra giorno {lo} e {hi}')
    return rs, out

