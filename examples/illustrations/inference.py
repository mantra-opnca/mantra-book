"""Conditional comparisons, predictive scores and approximations."""
from draw import *



def rows(key,start):
    s=(ROOT/'chapters'/f'{key}.qmd').read_text().split(start,1)[1]
    block=s.split('\n\n',1)[0]
    return [[a.strip().replace('−','-') for a in line.strip('|').split('|')]
            for line in block.splitlines() if line.startswith('|') and '--' not in line]


def age():
    c=Canvas(298,'Log clearance versus age on standardized scales')
    x,y=scale(-2,2,54,449),scale(-.7,.7,237,30)
    for t in [-.5,0,.5]:
        c.line(54,y(t),449,y(t),MUTED if t==0 else GRID)
        c.text(45,y(t)+5,label(t),16,INK,'end')
    for t in [-2,-1,0,1,2]:
        c.line(x(t),30,x(t),237,GRID)
        c.text(x(t),259,label(t),16)
    c.text(252,284,'Age (SDs from the mean)')
    adj=(.1-.5*.6)/(1-.5**2)
    for slope,col,dash in [(.1,BLUE,'8 6'),(adj,SEA,'')]:
        c.line(x(-2),y(-2*slope),x(2),y(2*slope),col,3.5,dash)
        c.dot(x(2),y(2*slope),5,col)
    c.text(481,36,'Log clearance',18,INK,'start',True)
    c.text(481,59,'in SDs from the mean',16,MUTED,'start')
    c.heading(481,106,'Age alone',BLUE)
    c.text(481,130,'Slope +0.10',17,INK,'start')
    c.heading(481,208,'At mean log weight')
    c.text(481,232,f'Slope −{abs(adj):.3f}',17,INK,'start')
    c.save('adjusted-age','covariates')


def scores():
    c=Canvas(337,'Paired change in held-out log predictive density')
    table=rows('model-selection','| Participant | Without weight')
    assert len(table)==6
    x=scale(-1,1,100,620)
    c.heading(100,32,'Favors no effect',CLAY)
    c.text(620,32,'Favors weight effect',19,SEA,'end',True)
    for t in [-1,-.5,0,.5,1]:
        c.line(x(t),53,x(t),278,INK if t==0 else GRID)
        c.text(x(t),300,label(t),16)
    for i,(person,old,new,delta) in enumerate(table):
        d=float(delta)
        assert abs(float(new)-float(old)-d)<.0011
        y=72+i*37
        col=SEA if d>0 else CLAY
        c.text(22,y+6,person,17,INK,'start',True)
        c.line(x(0),y,x(d),y,col,4)
        c.dot(x(d),y,7,col)
        c.text(x(d)+(14 if d>0 else -14),y+6,f'{d:+.3f}'.replace('-','−'),16,col,'start' if d>0 else 'end')
    c.text(360,326,'Log predictive density with weight minus that without weight',17)
    c.save('paired-scores','model-selection')


def weights():
    c=Canvas(263,'Influence of each of four importance draws')
    # Each rectangle is a fraction of the same total raw weight of twelve.
    for y,values in [(67,[3,3,3,3]),(179,[1,1,1,9])]:
        ess=sum(values)**2/sum(v*v for v in values)
        c.heading(27,y-24,'Equal weights' if ess==4 else 'One influential draw')
        c.text(691,y-24,f'Effective sample size  {ess:.2f}',17,INK,'end')
        x=28
        for i,(w,fill) in enumerate(zip(values,[MIST,FOAM,SAND,INK])):
            width=664*w/sum(values)
            c.box(x,y-6,width,54,fill,PAPER,2,r=4)
            c.text(x+width/2,y+27,w,21,PAPER if i==3 else INK,bold=True)
            x+=width
    c.save('weight-shares','monte-carlo')


def approximation():
    c=Canvas(300,'Normal approximations at a fixed population parameter value')
    for left,col,title,subtitle,mu,sigma in [
            (26,BLUE,'Half the variance','Gap 0.0966',0,sqrt(.5)),
            (380,CLAY,'Mean shifted by one SD','Gap 0.5000',1,1)]:
        x=scale(-3.5,4.5,left,left+305)
        y=scale(0,1.5,230,72)
        gap=(sigma**2+mu**2-1-log(sigma**2))/2
        assert subtitle.endswith(f'{gap:.4f}')
        c.heading(left,33,title,col)
        c.text(left,59,subtitle,17,INK,'start')
        c.line(left,230,left+305,230,MUTED)
        for z in (-2,0,2,4):
            c.line(x(z),228,x(z),235,MUTED)
            c.text(x(z),254,label(z),16)
        samples=series(-3.5,4.5)
        curve=[(x(t),y(exp(-.5*((t-mu)/sigma)**2)/sigma)) for t in samples]
        c.path([(left,230),*curve,(left+305,230)],'none',0,fill=MIST if mu==0 else SAND)
        c.path(curve,col,3.5)
        c.path([(x(t),y(exp(-.5*t*t))) for t in samples],INK,2.6,'6 5')
    c.text(360,284,'Effect relative to the exact conditional mean (conditional SDs)',17)
    c.save('gaussian-gaps','variational')


def penalty():
    table=rows('high-dimensional','| $\\lambda$ | Weight exponent')
    assert len(table)==5
    c=Canvas(320,'Changes in two fitted size exponents as the penalty increases')
    x,y=scale(0,4,80,635),scale(-.8,1.2,248,59)
    for v in [-.5,0,.5,1]:
        c.line(66,y(v),659,y(v),MUTED if v==0 else GRID)
        c.text(53,y(v)+6,label(v),16,INK,'end')
    for j,col,dash,title,start in [(1,SEA,'','Weight',86),(2,CLAY,'7 6','Proxy',292),(3,BLUE,'2 6','Sum',471)]:
        c.line(start,28,start+43,28,col,3,dash)
        c.text(start+53,34,title,18,col,'start',True)
        points=[(x(i),y(float(row[j]))) for i,row in enumerate(table)]
        c.path(points,col,3,dash)
        for u,v in points:
            if j==1:
                c.dot(u,v,8,SEA,SEA)
            if j==2:
                c.box(u-6,v-6,12,12,CLAY,PAPER,1.5)
            if j==3:
                c.dot(u,v,4,BLUE,PAPER,1.4)
    for i,row in enumerate(table):
        assert abs(float(row[1])+float(row[2])-float(row[3]))<.0011
        c.text(x(i),272,row[0],17)
    c.text(357,302,'Penalty setting (five separate fits)',17)
    c.save('penalty-series','high-dimensional')


def errors():
    sys.path.insert(0,str(EX/'longitudinal'))
    import study
    params=data('longitudinal/points.json')['parameters']
    def results(history):
        return {i:y-m for i,y,m,_,_ in study.evaluate(study.normal_grid(params),params,history)}
    early,updated=results(()),results((.5,1,2,4))
    assert set(early)==set(updated) and len(early)==6
    assert [i for i in early if abs(updated[i])>abs(early[i])]==['P27']
    c=Canvas(345,'Change in error for the six withheld participants at eight hours')
    x=scale(-.26,.26,88,667)
    c.dot(90,29,6,PAPER,INK,2.5)
    c.text(107,35,'No samples',17,INK,'start')
    c.dot(356,29,7,SEA)
    c.text(372,35,'Four samples through 4 hours',17,INK,'start')
    for t in [-.2,-.1,0,.1,.2]:
        c.line(x(t),52,x(t),280,INK if t==0 else GRID)
        c.text(x(t),301,label(t),16)
    for i,person in enumerate(early):
        y=72+37*i
        col=SEA if person!='P27' else CLAY
        c.text(24,y+6,person,17,col,'start',True)
        c.line(x(early[person]),y,x(updated[person]),y,col,3)
        c.dot(x(early[person]),y,6,PAPER,INK,2.4)
        c.dot(x(updated[person]),y,7,col)
    c.text(366,332,'Observed minus predicted concentration at 8 hours (mg/L)',17)
    c.save('forecast-errors','cases')


def exchange():
    from math import tanh
    values = data('neural/predictions.json')
    c = Canvas(338, 'Elimination and the effect of dose on the difference in central amounts')
    y = scale(0,10,265,82)
    for left, xmax, xticks, title, unit, xlabel in [
        (46,100,[0,25,50,75,100],'Rate of elimination','mg/h','Central amount (mg)'),
        (395,24,[0,4,8,12,16,20,24],'Difference in central amount','% of dose','Time (h)')]:
        x = scale(0,xmax,left,left+290)
        c.heading(left,31,title)
        c.text(left,59,unit,16,MUTED,'start')
        for tick in [0,2,4,6,8,10]:
            c.path([(left,y(tick)),(left+290,y(tick))],GRID,1)
            c.text(left-11,y(tick)+5,tick,15,MUTED,'end')
        for tick in xticks:
            c.text(x(tick),288,tick,15,MUTED)
        c.text(left+145,319,xlabel,17)
        if xmax==100:
            c.path([(x(0),y(0)),(x(100),y(10))],SEA,3)
            c.path([(x(a),y(5*tanh(a/50))) for a in series(0,100)],CLAY,3,'7 5')
            c.text(x(60),y(8),'Hybrid',16,SEA,bold=True)
            c.text(x(72),y(3),'Fully neural',16,CLAY,bold=True)
        else:
            for i,dose,color in [(0,5,BLUE),(1,100,CLAY)]:
                points=[]
                for j,t in enumerate([.5,1,2,4,8,12,24],start=7*i):
                    gap=values['full'][j]-values['hybrid'][j]
                    points.append((x(t),y(100*gap/dose)))
                c.path(points,color,2.5,'5 4' if i==0 else '')
                for px,py in points:
                    c.dot(px,py,4.2,color,PAPER,1.2)
            c.text(x(12),y(7.7),'100 mg',16,CLAY,bold=True)
            c.text(x(18),y(.9),'5 mg',16,BLUE,bold=True)
    c.save('neural-exchange','high-dimensional')
