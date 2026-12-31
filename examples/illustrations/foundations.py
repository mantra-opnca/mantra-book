"""Study data, censoring, likelihood and estimation."""
from draw import *


def history():
    with (EX/'records/corrected.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert [(r['MIN'],r['TYPE'],r['SEQ']) for r in rows[:2]]==[('0','S','0'),('0','D','1')]
    assert rows[0]['MISS']=='1' and rows[1]['DOSE']=='100'
    assert rows[-2]['EXCLUDE']=='damaged tube' and rows[-1]['BLQ']=='1'
    assert rows[-1]['LIMIT']=='100' and len(rows)==9
    c=Canvas(288,'The nine records for P01, in event order')
    c.heading(24,34,'Time zero')
    c.heading(206,34,'Five measured results')
    c.heading(535,34,'Later samples')
    c.line(173,21,173,263)
    c.line(512,21,512,263)
    c.arrow([(25,172),(692,172)],MUTED,1.8)
    for i,(r,x) in enumerate(zip(rows,[45,122,219,286,353,420,487,557,662])):
        c.dot(x,172,4,INK,INK,1)
        c.text(x,202,label(int(r['MIN'])/60)+' h',17)
        if i==1:
            c.box(x-12,77,24,65,SAND,CLAY,2,12)
            c.box(x-12,77,24,32,CLAY,CLAY,2,11)
            c.box(x-12,95,24,14,CLAY)
            c.line(x-11,109,x+11,109,PAPER,2)
            continue
        c.box(x-14,76,28,68,PAPER,INK,2,12)
        if 2<=i<=7:
            h=48*float(r['CONC'])/3000
            color=SEA if i<7 else MUTED
            c.box(x-10,140-h,20,h,color,r=4)
            c.text(x,69,r['CONC'],16,color)
        c.box(x-18,77,36,10,INK,r=2)
        if i in (0,7):
            if i==7:
                c.line(x-21,144,x+20,92,PAPER,7)
                c.line(x-21,144,x+20,92,CLAY,4)
            else:
                c.text(x,123,'?',23,MUTED,bold=True)
        if i==8:
            c.arrow([(x,95),(x,133)],BLUE,3)
            c.text(x,69,'< 100',16,BLUE)
    for x,t,b in [(45,'Missing','sample'),(122,'Dose','100 mg'),(353,'Concentration','ng/mL'),
                  (557,'Excluded','damaged'),(662,'Censored','below limit')]:
        c.text(x,235,t,16,INK,bold=True)
        c.text(x,257,b,16,MUTED)
    c.save('event-order','study-data')


def censoring():
    c=Canvas(302,'Two normal assay distributions with a common reporting limit')
    x=scale(-.25,.55,48,680)
    for mu,base,col,shade in [(.03,125,SEA,FOAM),(.30,232,BLUE,MIST)]:
        def curve(z):
            return base-76*exp(-.5*((z-mu)/.08)**2)
        pts=[(x(z),curve(z)) for z in series(-.25,.10)]
        c.path([(48,base),*pts,(x(.10),base)],col,1,fill=shade)
        c.path([(x(z),curve(z)) for z in series(-.25,.55,320)],col,3)
        c.line(48,base,680,base,MUTED)
        p=.5*(1+erf((.1-mu)/(.08*sqrt(2))))
        c.text(56,base-58,f'Mean {mu:.2f}',17,col,'start',True)
        c.text(56,base-33,f'{100*p:.2f}% below',17,INK,'start')
    c.line(x(.1),33,x(.1),232,CLAY,2,'5 4')
    c.text(x(.1)+10,30,'Limit 0.10 mg/L',17,CLAY,'start',True)
    for t in [-.2,-.1,0,.1,.2,.3,.4,.5]:
        c.text(x(t),255,label(t),16)
    c.text(360,285,'Assay result (mg/L)',18,INK)
    c.save('censoring-area','observation-models')


def laplace():
    sys.path.insert(0,str(EX/'estimation'))
    from integrate import negative_log_joint as q
    # Numerically locate the mode and evaluate centered curvature independently.
    a,b=-.1,.1
    for _ in range(45):
        l,r=(2*a+b)/3,(a+2*b)/3
        if q(l)<q(r):
            b=r
        else:
            a=l
    # Round the fitted location and curvature before scaling the tiny residuals.
    # The last digits of the minimum depend on the platform math library.
    m=round((a+b)/2,7)
    h=.00002
    curvature=round((q(m+h)-2*q(m)+q(m-h))/h**2,2)
    assert abs(m-.03005)<.00001 and abs(curvature-661.22)<.1
    c=Canvas(355,'The integrand and the departure from the local quadratic')
    x=scale(-3,3,80,680)
    def actual(u):
        return exp(q(m)-q(m+u/sqrt(curvature)))
    c.heading(24,30,'Density relative to the peak')
    c.line(404,24,440,24,SEA,4)
    c.text(452,30,'Joint',17,INK,'start')
    c.line(534,24,570,24,SEA,4)
    c.line(534,24,570,24,PAPER,2,'6 6')
    c.text(582,30,'Quadratic',17,INK,'start')
    U=series(-3,3,300)
    for i in range(-3,4):
        c.line(x(i),47,x(i),297)
        c.text(x(i),318,label(i),16)
    for base,unit,levels in [(161,111,[0,.5,1]),(255,25000,[-.001,0,.001])]:
        for v in levels:
            c.line(80,base-v*unit,680,base-v*unit,MUTED if v==0 else GRID)
            c.text(71,base-v*unit+5,label(v),16,INK,'end')
    c.path([(x(u),161-111*actual(u)) for u in U],SEA,5)
    c.path([(x(u),161-111*exp(-u*u/2)) for u in U],PAPER,2.2,'6 6')
    c.box(10,176,699,35,PAPER)
    c.heading(24,201,'Joint minus quadratic',BLUE)
    c.path([(x(u),255-25000*(actual(u)-exp(-u*u/2))) for u in U],BLUE,3)
    c.text(380,344,'Distance from the mode (local SDs)')
    c.save('laplace-density','marginal-likelihood')


def steps():
    # Curves of equal squared distance about the minimum of g's local metric model.
    a,b,d=49977,-21032,12598
    sx=100/(a-b*b/d)
    sy=-b/d*sx
    c=Canvas(365,'Effect of the off-diagonal entry on the proposed step')
    x,y=scale(-.002,.016,61,443),scale(-.005,.027,295,23)
    c.line(x(0),23,x(0),295,MUTED)
    c.line(61,y(0),443,y(0),MUTED)
    for i in (0,4,8,12,16):
        c.text(x(i*.001),319,i,16)
    for i in (0,5,10,15,20,25):
        c.text(52,y(i*.001)+5,i,16,INK,'end')
    for level in (.075,.25,.5,.674):
        loop=[]
        for t in series(0,2*pi):
            dx=sqrt(level/(a-b*b/d))*cos(t)
            dy=sqrt(level/d)*sin(t)-b/d*dx
            loop.append((x(sx+dx),y(sy+dy)))
        c.path(loop,'#86afa8',1.6)
    c.arrow([(x(0),y(0)),(x(sx),y(sy))],SEA,4)
    c.arrow([(x(0),y(0)),(x(100/a),y(0))],CLAY,4)
    c.dot(x(0),y(0),5,INK)
    c.dot(x(sx),y(sy),5,GOLD,INK)
    c.text(249,347,'Change in log volume (× 0.001)',17)
    c.heading(457,56,'Vertical axis',INK)
    c.text(457,81,'Change in log absorption',17,INK,'start')
    c.text(457,104,'rate (× 0.001)',17,INK,'start')
    for yy,name,value,col in [(166,'Full matrix',f'(+{1000*sx:.2f}, +{1000*sy:.2f})',SEA),(246,'Diagonal only','(+2.00, 0)',CLAY)]:
        c.arrow([(458,yy),(490,yy)],col,3)
        c.text(503,yy+6,name,18,col,'start',True)
        c.text(502,yy+32,value,17,INK,'start')
    c.save('metric-step','optimization')


def shared():
    c=Canvas(269,'One participant effect and two independent occasion effects')
    c.node(358,46,210,'Participant effect','b shared by both',INK)
    for x,i in [(130,1),(590,2)]:
        c.node(x,115,190,f'Occasion {i}',f'Effect u{i}',MIST)
        c.arrow([(x,146),(x,182)],BLUE)
        c.node(x,216,194,f'Result {i}',f'b + u{i}')
        c.arrow([(358,78),(358,161),(x+(-1 if i==2 else 1)*70,161),
                 (x+(-1 if i==2 else 1)*70,182)])
    c.dot(358,161,5,GOLD,INK)
    c.text(360,225,'Same participant',17,MUTED)
    c.save('occasion-effects','staged-estimation')


def nuisance():
    c=Canvas(344,'Fixing and estimating a nuisance coordinate')
    x,y=scale(-.27,.27,49,365),scale(-.27,.27,316,22)
    points=[(x(cos(t)/sqrt(19)),y(-.9*cos(t)/sqrt(19)+sin(t)/10)) for t in series(0,2*pi)]
    c.path(points,SEA,2.6,fill=FOAM)
    c.line(x(0),22,x(0),318,MUTED)
    c.line(44,y(0),380,y(0),MUTED)
    c.text(390,y(0)+5,'u',18)
    c.text(x(0)-16,29,'v',18)
    c.line(x(-.25),y(.225),x(0),y(0),SEA,2.3,'6 5')
    for u,v,col in [(.1,0,CLAY),(1/sqrt(19),-.9/sqrt(19),SEA)]:
        c.line(x(u),y(v),x(u),y(0),col,1.8,'4 4')
        c.dot(x(u),y(v),7,col)
    c.arrow([(x(0),y(0)),(x(.1)-6,y(0))],CLAY,3)
    c.arrow([(x(0),y(0)),(x(.229)-5,y(-.206)+4)],SEA,3)
    c.dot(x(0),y(0),5,INK)
    c.text(x(.1),y(0)-14,'0.10',16,CLAY,bold=True)
    c.text(x(.229),y(0)-14,'0.229',16,SEA,bold=True)
    c.heading(422,64,'Fix v at zero',CLAY)
    c.text(422,94,'Follow the horizontal',18,INK,'start')
    c.text(422,118,'line to the boundary.',18,INK,'start')
    c.heading(422,188,'Estimate v with u')
    c.text(422,218,'Follow v = −0.9u to the',18,INK,'start')
    c.text(422,242,'rightmost point on the',18,INK,'start')
    c.text(422,266,'same contour.',18,INK,'start')
    c.save('profile-contour','uncertainty')
