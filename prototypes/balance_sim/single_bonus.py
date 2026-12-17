from city2 import *
D=1.5/.85
if __name__=='__main__':
    print('--- seconda citta: un bonus alla volta (cassa in € reali /0,85)')
    b=lambda **o: dict(d=1,k=D/o.pop('M',1),**o)
    batch({
     'carte x1,5':b(M=1.5),'carte x2':b(M=2),'carte x2,5':b(M=2.5),'carte x3':b(M=3),'carte x4':b(M=4),
     'cassa 1.000':b(cash=1000/.85),'cassa 5.000':b(cash=5000/.85),'cassa 50.000':b(cash=50000/.85),
     '+4 tasche':b(pock=4),'+8 tasche':b(pock=8),
     '1 sbustatore':b(lv=dict(sbust=1)),
     'parte da retro 2':b(rb=2),'parte da retro 3':b(rb=3),'parte da retro 4':b(rb=4),
     'sveglia +1 min':b(lv=dict(alarm=2)),
     'x2 + 5.000 + 4 tasche':b(M=2,cash=5000/.85,pock=4),
     'x2 + retro 3 + 5.000':b(M=2,rb=3,cash=5000/.85),
     'x2,5 + retro 3 + 5.000':b(M=2.5,rb=3,cash=5000/.85),
    })
    for d in (2,3):
        print('--- d =',d)
        batch({f'carte x{M}':dict(d=d,k=D**d/M) for M in (2,3,4,6,8,12)})
    print('--- difficolta piu dolce: costi x1,25^d')
    batch({f'd={d} carte x{M}':dict(d=d,k=(1.25/.85)**d/M) for d in (1,2,3) for M in (1,1.5,2,3)})
