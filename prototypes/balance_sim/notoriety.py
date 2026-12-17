"""Proposta: Notorieta 10/15/20/25 per citta, velocita +20%/+40%, carte +15% per punto fino a un tetto, sigillate escluse dal moltiplicatore."""
from city2 import *
import city2
D=1.5/.85
# ordine d'acquisto tipico: (nome, prezzo, effetto)
SHOP=[('soldi 1000',3),('aspiratore',5),('tasche',2),('corriere',4),('sveglia1',3),('soldi 5000',6),('tasche',4),('sveglia2',6),('ladro',5),('raffica',4),('sbust',2),('clienti',4),('occhiali+catalogo',4),('granata',10)]
def perks(N):
    o=dict(lv={}); cash=0; own=[]
    for n,p in SHOP:
        if p>N: break
        N-=p; own.append(n)
        if n=='soldi 1000': cash=1000
        if n=='soldi 5000': cash=5000
        if n=='tasche': o['pock']=o.get('pock',0)+2
        k={'aspiratore':('vac',1),'corriere':('courier',1),'sveglia1':('alarm',1),'sveglia2':('alarm',2),'ladro':('gang',1),'raffica':('mago',2),'sbust':('sbust',1),'clienti':('mine',1),'granata':('gren',1)}.get(n)
        if k: o['lv'][k[0]]=k[1]
    return o,cash,len(own)
if __name__=='__main__':
    for cap in (12,99):
        for name,sp in (('lento',1),('+20%',1.2),('+40%',1.4)):
            N=0; cs={}
            for city in range(2,9):
                N+=(10+5*min(city-2,3))*sp; d=min(city-1,3); M=min(cap,1+.15*N)
                o,cash,n=perks(N); o['cash']=cash/.85**d
                cs[f'tetto {cap} {name} citta {city} N{N:.0f} x{M:.1f} {n} bonus']=dict(d=d,k=D**d/M,**o)
            batch(cs,5)
