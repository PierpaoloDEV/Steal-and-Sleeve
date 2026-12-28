"""PROTOTIPO (#221), da buttare: disegna le cornici delle tre direzioni come SVG.
Uso: python frames.py <cartella>; poi Inkscape le esporta in PNG (vedi README)."""
import math, sys, pathlib
OUT = pathlib.Path(sys.argv[1])
# scuro, medio, chiaro della rarita; metallo dei profili (scuro, medio, chiaro)
RAR = {
 0: dict(c=("#5d6570","#929ba6","#c3cad2"), m=("#4c5058","#858b94","#cdd2d8"), rough=1.0, stars=1),
 1: dict(c=("#1f6b3a","#46a963","#92e0a0"), m=("#6b4a24","#b98a4c","#f0d2a0"), rough=.7, stars=2),
 3: dict(c=("#4c1a86","#8f45d8","#cf9bff"), m=("#66758c","#cfd6ea","#ffffff"), rough=.25, stars=4),
 4: dict(c=("#7c1218","#d8383a","#ff8f7c"), m=("#8a4b06","#f2b429","#fff3b0"), rough=.2, stars=5),
 2: dict(c=("#123f8c","#2f74d6","#6fb0ff"), m=("#66758c","#b9c8dc","#ffffff"), rough=.35, stars=3),
 5: dict(c=("#a85a08","#f0a81a","#ffe27a"), m=("#8a4b06","#f2b429","#fff3b0"), rough=.15, stars=6),
}
INK="#241c2b"
def star(cx,cy,r,inner=.48,n=5,rot=-90):
    return "M"+" L".join(f"{cx+(r if i%2==0 else r*inner)*math.cos(math.radians(rot+i*180/n)):.1f} {cy+(r if i%2==0 else r*inner)*math.sin(math.radians(rot+i*180/n)):.1f}" for i in range(2*n))+"Z"
def rrect(x,y,w,h,r):
    return f"M{x+r} {y}H{x+w-r}A{r} {r} 0 0 1 {x+w} {y+r}V{y+h-r}A{r} {r} 0 0 1 {x+w-r} {y+h}H{x+r}A{r} {r} 0 0 1 {x} {y+h-r}V{y+r}A{r} {r} 0 0 1 {x+r} {y}Z"
def bevel(id,blur,scale,spec,noise=0,freq=".035",exp=22):
    n=(f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="4" seed="7" result="t"/>'
       f'<feColorMatrix in="t" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 {noise} {noise} 0 0 0" result="n"/>'
       '<feComposite in="b" in2="n" operator="arithmetic" k2="1" k3="1" result="h"/>') if noise else '<feOffset in="b" result="h"/>'
    return f'''<filter id="{id}" x="-10%" y="-10%" width="120%" height="125%" color-interpolation-filters="sRGB">
<feGaussianBlur in="SourceAlpha" stdDeviation="{blur}" result="b"/>{n}
<feDiffuseLighting in="h" surfaceScale="{scale}" diffuseConstant="1.25" lighting-color="#fff" result="d"><feDistantLight azimuth="245" elevation="52"/></feDiffuseLighting>
<feSpecularLighting in="h" surfaceScale="{scale}" specularConstant="{spec}" specularExponent="{exp}" lighting-color="#fff" result="s"><feDistantLight azimuth="245" elevation="48"/></feSpecularLighting>
<feComposite in="SourceGraphic" in2="d" operator="arithmetic" k1="1" result="l"/>
<feComposite in="s" in2="SourceAlpha" operator="in" result="s2"/>
<feComposite in="l" in2="s2" operator="arithmetic" k2="1" k3="1" result="o"/>
<feComposite in="o" in2="SourceAlpha" operator="in"/></filter>'''
def defs(r):
    c,m=r["c"],r["m"]
    g=lambda i,a,ang="x2='0' y2='1'":f'<linearGradient id="{i}" x1="0" y1="0" {ang}>'+"".join(f'<stop offset="{o}" stop-color="{k}"/>' for o,k in a)+'</linearGradient>'
    return ("<defs>"+g("body",[(0,c[2]),(.35,c[1]),(1,c[0])])+g("metal",[(0,m[2]),(.3,m[1]),(.52,m[2]),(.75,m[1]),(1,m[0])],"x2='.6' y2='1'")
     +g("parch",[(0,"#fff6df"),(1,"#e9d3a6")])+g("atk",[(0,"#ff9a4a"),(1,"#c63d14")])+g("def",[(0,"#63b4f2"),(1,"#1c559c")])
     +g("gold",[(0,"#fff2ac"),(.5,"#f6b92b"),(1,"#b86a0c")])+g("fade",[(0,"#140d1c")and(0,"#140d1c"),(1,"#140d1c")])
     +bevel("big",5,9,.45,.28*r["rough"]+.04)+bevel("trim",2.2,5,.9)+bevel("soft",1.6,3,.25,.10,".05")+bevel("badge",4,7,.7)
     +'<filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feGaussianBlur in="SourceAlpha" stdDeviation="5"/><feOffset dy="5" result="o"/><feFlood flood-color="#0c0712" flood-opacity=".65"/><feComposite in2="o" operator="in" result="s"/><feMerge><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
     +'<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="9"/></filter></defs>')
def p(d,fill,f="",stroke="",w=0,extra=""):
    return f'<path d="{d}" fill="{fill}" fill-rule="evenodd"'+(f' filter="url(#{f})"' if f else "")+(f' stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"' if stroke else "")+f' {extra}/>'
def grp(s,f="sh"): return f'<g filter="url(#{f})">{s}</g>'
def stars(n,cx,cy,r,gap,vert=False,ink=3):
    o=""
    for i in range(n):
        k=(i-(n-1)/2)*gap
        x,y=(cx,cy+i*gap) if vert else (cx+k,cy)
        o+=p(star(x,y,r),INK,stroke=INK,w=ink*2)+p(star(x,y,r),"url(#gold)","trim")
    return o
def burst(cx,cy,r,m="url(#metal)"):
    return grp(p(star(cx,cy,r,.80,10),INK,stroke=INK,w=5)+p(star(cx,cy,r,.80,10),m,"trim")+p(star(cx,cy,r*.82,.82,10),"url(#atk)","badge"))
def shield(cx,cy,r,m="url(#metal)"):
    f=lambda k:f"M{cx-r*.86*k} {cy-r*.82*k}Q{cx} {cy-r*1.08*k} {cx+r*.86*k} {cy-r*.82*k}V{cy+r*.12*k}Q{cx+r*.8*k} {cy+r*.72*k} {cx} {cy+r*1.06*k}Q{cx-r*.8*k} {cy+r*.72*k} {cx-r*.86*k} {cy+r*.12*k}Z"
    return grp(p(f(1),INK,stroke=INK,w=5)+p(f(1),m,"trim")+p(f(.82),"url(#def)","badge"))
def gem(cx,cy,r,c):
    pts=[(cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a))) for a in range(-90,270,60)]
    inn=[(cx+(x-cx)*.55,cy+(y-cy)*.55) for x,y in pts]
    o=p("M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in pts)+"Z",c[1],stroke=INK,w=3)
    for i in range(6):
        a,b=pts[i],pts[(i+1)%6];d,e=inn[(i+1)%6],inn[i]
        o+=f'<path d="M{a[0]} {a[1]}L{b[0]} {b[1]}L{d[0]} {d[1]}L{e[0]} {e[1]}Z" fill="{"#fff" if i in(4,5) else "#000"}" opacity="{[.12,.28,.38,.25,.35,.55][i]}"/>'
    return o
def spiral(x,y,s,sx=1,sy=1):
    return f"M{x} {y}c{sx*s*.9} {-sy*s*.1} {sx*s*1.25} {sy*s*.55} {sx*s*.85} {sy*s*.85}c{-sx*s*.35} {sy*s*.25} {-sx*s*.75} {-sy*s*.1} {-sx*s*.5} {-sy*s*.45}c{sx*s*.12} {-sy*s*.16} {sx*s*.36} {-sy*s*.05} {sx*s*.28} {sy*s*.12}"
def D(k,r): return A(k,r,True)
def A(k,r,plus=False):
    arch="M66 452V232A190 190 0 0 1 446 232V452Z"
    under=grp(p(rrect(5,5,502,706,36)+arch,"url(#body)","big"),"big") if False else p(rrect(4,4,504,708,36),INK)+p(rrect(9,9,494,698,32)+arch,"url(#body)","big")
    # l'arco resta vuoto anche nel fondo scuro
    under=f'<mask id="hole"><rect width="512" height="716" fill="#fff"/><path d="{arch}" fill="#000"/></mask><g mask="url(#hole)">{under}</g>'
    under+=p(rrect(15,15,482,686,27),"none","trim","url(#metal)",[5,6,8,8,9,10][k])
    under+=p(arch,"none","",INK,20)+p(arch,"none","trim","url(#metal)",[12,13,14,15,16,17][k])
    if k<2:
        for x,y in((40,480),(472,480),(40,300),(472,300)): under+=p(f"M{x-8} {y}a8 8 0 1 0 16 0a8 8 0 1 0 -16 0Z","url(#metal)","trim")
    if k>=2:
        for sx in(1,-1):
            x=256-sx*224
            for i in range([0,0,3,4,5,7][k]):
                y=300+i*[0,0,48,36,30,24][k]
                under+=p(f"M{x+sx*4} {y-14}l{sx*11} 14l{-sx*11} 14l{-sx*11} -14Z","url(#metal)","trim")
    if k>=4:
        under+=p("M256 14l22 24 26 -16 -6 34H214l-6 -34 26 16Z","url(#metal)","trim",INK,2)
    over=""
    pan=rrect(70,462,372,218,22)
    over+=grp(p(pan,INK,stroke="url(#metal)",w=9)+p(pan,"url(#parch)","soft"))
    # nastro
    c=r["c"]
    for sx in(1,-1):
        x=256-sx*256
        f=lambda v:x+sx*v
        over+=p(f"M{f(8)} 436L{f(66)} 424V492L{f(8)} 506L{f(26)} 470Z",c[0],"soft",INK,4)+p(f"M{f(40)} 482L{f(66)} 492V474Z",INK)
    rib="M36 418Q256 386 476 418V482Q256 450 36 482Z"
    over+=grp(p(rib,"url(#body)","soft",INK,5)+p("M42 426Q256 394 470 426","none","","url(#metal)",4)+p("M42 474Q256 442 470 474","none","","url(#metal)",4))
    if not plus: over+=stars(r["stars"],256,506,17,42)
    if not plus or k<4: over+=p("M150 582H362","none","",c[1],2.5)+p("M256 574l9 8 -9 8 -9 -8Z",c[1])
    over+=burst(72,634,64)+shield(440,634,62)
    if plus:
        n=r["stars"]; h=50+n*35
        bk=f"M22 -4H76V{h}L49 {h-20}L22 {h}Z"
        over+=grp(p(bk,INK,stroke=INK,w=8)+p(bk,"url(#body)","soft")+p(f"M27 -4V{h-10}L49 {h-26}L71 {h-10}V-4","none","","url(#metal)",3))+stars(n,49,32,14,35,True)
    else: over+=grp(p("M20 60a40 40 0 1 0 80 0a40 40 0 1 0 -80 0Z","url(#metal)","trim",INK,3)+gem(60,60,28,c))
    over+=grp(p("M412 60a40 40 0 1 0 80 0a40 40 0 1 0 -80 0Z","url(#metal)","trim",INK,3))
    return under,over
def B(k,r):
    c=r["c"]; full=k==5
    win=rrect(18,18,476,414,20) if full else rrect(34,82,444,338,8)
    under=f'<mask id="hole"><rect width="512" height="716" fill="#fff"/><path d="{win}" fill="#000"/></mask><g mask="url(#hole)">'+p(rrect(0,0,512,716,32),"#17121c")+p(rrect(15,15,482,686,20),"url(#body)","big")+"</g>"
    under+=p(win,"none","",INK,8)+p(win,"none","trim","url(#metal)",[4,0,5,0,0,7][k])
    over=""
    plate=lambda y,h,x=24,w=464:f"M{x+16} {y}H{x+w-16}Q{x+w} {y+h/2} {x+w-16} {y+h}H{x+16}Q{x} {y+h/2} {x+16} {y}Z"
    def pl(y,h): return grp(p(plate(y,h),INK,stroke=INK,w=6)+p(plate(y,h),"url(#metal)","trim")+p(plate(y+5,h-10,31,450),"url(#parch)","soft"))
    if full:
        over+=grp(p("M176 34q-40 -34 -112 -18q40 6 56 24Zm160 0q40 -34 112 -18q-40 6 -56 24Z","url(#metal)","trim",INK,2)+p("M214 34l-10 -30 28 16 24 -20 24 20 28 -16 -10 30Z","url(#metal)","trim",INK,2))
    box=rrect(38,456,436,170,10)
    over+=p(box,INK,"",INK,8)+p(box,"url(#metal)","trim","url(#metal)",5)+p(rrect(43,461,426,160,7),"url(#parch)","soft")
    if k>=2:
        for sx in(1,-1):
            for sy in(1,-1):
                over+=p(spiral(256-sx*204,541-sy*70,26,sx,sy),"none","",c[1],2.5,'opacity=".75"')
    over+=pl(28,52)+pl(410,48)
    over+=stars(r["stars"],[0,0,0,0,0,0][k]+458-(r["stars"]-1)*13,434,11,26,ink=2)
    st="M268 612H470Q494 646 470 682H268Q244 646 268 612Z"
    over+=grp(p(st,INK,stroke=INK,w=7)+p(st,"url(#metal)","trim")+p("M273 619H466Q484 646 466 675H273Q254 646 273 619Z",c[0],"soft"))
    over+=burst(292,647,24,"#fff3d0")+shield(388,647,23,"#fff3d0")+p("M374 0Z","none")
    return under,over
def C(k,r):
    c=r["c"]
    slab="M0 566L512 494V716H0Z"
    clip=f'<clipPath id="card"><path d="{rrect(0,0,512,716,32)}"/></clipPath>'
    o=""
    under=clip+f'<g clip-path="url(#card)">'
    if k==5: under+=p("M0 520L512 448V500L0 572Z","#fff3b0")+p("M0 534L512 462V500L0 572Z","#e0433f")
    if k==2: under+=p("M0 542L512 470V500L0 572Z","#bfe0ff")
    # sottile cornice, sotto la creatura
    under+=p(rrect(0,0,512,716,32)+rrect(13,13,486,690,22),"url(#body)","trim")+p(rrect(13,13,486,690,22),"none","",INK,4)
    if k==5: under+=p(rrect(22,22,468,672,16),"none","trim","url(#metal)",4)
    under+="</g>"
    o+=clip+'<g clip-path="url(#card)">'+p(slab,INK)+p("M0 574L512 502V716H0Z","url(#body)","soft")
    pat=""
    if k==0:
        for i in range(26):
            for j in range(3): pat+=f'<circle cx="{i*22+(j%2)*11}" cy="{704-j*16}" r="{6-j*1.7}"/>'
    if k==2:
        for i in range(-4,18): pat+=f'<path d="M{i*40} 716l60 -240h16l-60 240Z"/>'
    if k==5:
        for i in range(40):
            a=math.radians(180+i*4.6); b=math.radians(182.1+i*4.6)
            pat+=f'<path d="M256 760L{256+600*math.cos(a):.0f} {760+600*math.sin(a):.0f}L{256+600*math.cos(b):.0f} {760+600*math.sin(b):.0f}Z"/>'
    o+=f'<clipPath id="sl"><path d="M0 574L512 502V716H0Z"/></clipPath><g clip-path="url(#sl)" fill="{"#fff" if k else "#000"}" opacity="{[.16,0,.13,0,0,.34][k]}">{pat}</g>'
    o+=p("M0 566L512 494","none","","url(#metal)",7)+p(rrect(0,560,512,156,32),"none")+"</g>"
    # segnalibro: piu lungo quanto piu e rara
    n=r["stars"]; h=58+n*40
    bk=f"M26 -4H88V{h}L57 {h-22}L26 {h}Z"
    o+=grp(p(bk,INK,stroke=INK,w=8)+p(bk,"url(#body)","soft")+p(f"M32 -4V{h-12}L57 {h-29}L82 {h-12}V-4","none","","url(#metal)",3))+stars(n,57,34,16,40,True)
    o+=burst(58,662,44,"#fff3d0")+shield(454,662,43,"#fff3d0")
    return under,o
for name,fn in dict(A=A,B=B,C=C,D=D).items():
    for k,r in RAR.items():
        if name in "BC" and k not in (0,2,5): continue
        for part,s in zip(("under","over"),fn(k,r)):
            (OUT/f"{name}_{k}_{part}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="512" height="716" viewBox="0 0 512 716">{defs(r)}{s}</svg>',encoding="utf-8")
