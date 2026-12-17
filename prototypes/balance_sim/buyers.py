from city2 import *
from notoriety import perks
import sim
D=1.5/.85
if __name__=='__main__':
    print('bustina media', round(sim.PACK,2))
    batch({'citta 1 compra':dict(k=1,buyer=True)})
    for nm,f in (('A prezzo segue valore',lambda d,M:1),('B come A ma x1,2^d/0,85^d',lambda d,M:(1.2/.85)**d),('C solo carte',lambda d,M:(1.2/.85)**d/M)):
        cs={}; N=0
        for city in (2,3,4,5):
            N+=10+5*min(city-2,3); d=min(city-1,3); M=min(12,1+.15*N); o,cash,n=perks(N); o['cash']=cash/.85**d
            cs[f'{nm} citta {city} x{M:.1f}']=dict(d=d,k=D**d/M,buyer=True,pp=f(d,M),**o)
        batch(cs)
