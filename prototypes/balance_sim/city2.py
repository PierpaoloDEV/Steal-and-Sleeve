"""Città successive: tutto in € 'della prima città', quindi ricavo x0,85 e costi x1,5 diventano un solo fattore k sui costi."""
import sys, json
from concurrent.futures import ProcessPoolExecutor
import sim
from proposal import cfg_prop
def med(v): v=sorted(v); return v[len(v)//2]
def scale(c,k,villa_k=None):
    villa_k=k if villa_k is None else villa_k
    for a in ('arm','line','dup','fair'): c[a]*=k
    c['villa']*=villa_k
    c['expand']={a:b*k for a,b in c['expand'].items()}
    c['shop_to']={a:[x*k for x in b] for a,b in c['shop_to'].items()}
    c['new_shop']=[x*k for x in c['new_shop']]
    c['vehicles']=[(a,b,p*k,r) for a,b,p,r in c['vehicles']]
    c['U']={a:(v,[(p*k,r) for p,r in pr]) for a,(v,pr) in c['U'].items()}
    return c
BASE_COMFORT=list(sim.COMFORT)
def one(job):
    tag,o,seed=job; k=o['k']; d=o.get('d',0); sim.PP=o.get('pp',1.)
    c=scale(cfg_prop(),k,o.get('villa_k')); sim.COMFORT[:]=[x*k for x in BASE_COMFORT]
    c['U']['jacket']=([x+o.get('pock',0) for x in c['U']['jacket'][0]],c['U']['jacket'][1])
    sim.PROF['x']=dict(look=4.7*(1+.08*d),duty=1-.04*d,caught=.12+.04*d)
    old=sim.State.__init__
    def init(s,cfg,prof='tipico'):
        old(s,cfg,prof); s.rb=o.get('rb',1)
        for a,b in o.get('lv',{}).items(): s.lv[a]=b
    sim.State.__init__=init
    # cassa iniziale: si aggiunge al primo incasso al posto della Segreta garantita
    os=sim.sell; first=[True]
    def sell(s,dep,T,rng=None):
        r=os(s,dep,T,rng)
        if first[0]: first[0]=False; return (r[0]-40+o.get('cash',0),)+r[1:]
        return r
    sim.sell=sell
    try: c['shelf']=10000*k; r=sim.run(c,'x',seed=seed,maxday=600,buyer=o.get('buyer',False))
    finally: sim.sell=os; sim.State.__init__=old
    return tag,r['miles'],r['hist'][-1]['day'],r['hist'][-1]['mins']
def batch(cases,n=3):
    jobs=[(t,o,i) for t,o in cases.items() for i in range(n)]; res={}
    with ProcessPoolExecutor() as ex:
        for t,m,dd,mm in ex.map(one,jobs): res.setdefault(t,[]).append(m)
    for t in cases:
        out=[]
        for key in ('retro 2','retro 3','retro 4','retro 5','retro 6','villa'):
            z=[m.get(key,(999,99999)) for m in res[t]]
            out.append(f"{key} g{med([a for a,_ in z]):<3d}{med([b for _,b in z])/60:5.1f}h")
        print(f'{t:40s}','  '.join(out),flush=True)
if __name__=='__main__':
    w=sys.argv[1]
    if w=='k': batch({f'k={k}':dict(k=k) for k in (.3,.5,.7,1,1.4,1.76,2.5,3.11,5.5)})
    if w=='raw': batch({f'd={d} senza bonus':dict(k=(1.5/.85)**d,d=d) for d in (0,1,2,3)})
