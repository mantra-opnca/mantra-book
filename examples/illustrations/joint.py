"""Empirical results from the joint model examples and two recovery studies."""
from statistics import median
from draw import Canvas, EX, INK, SEA, CLAY, GRID, MIST, MUTED, PAPER, FOAM, SAND, BLUE, label, scale
import csv
from math import log


def records(name):
    with (EX/'joint'/(name+'.csv')).open() as f:
        return [{k: (v if k=='clock' else float(v)) for k,v in row.items()}
                for row in csv.DictReader(f)]


def potency():
    rows = records('potency')
    assert len(rows)==100
    c = Canvas(422,'Variance of the log EC50 effect in 100 paired analyses')
    c.text(28,33,'Sequential estimate of the variance',20,INK,'start',True)
    c.line(474,26,506,26,MUTED,2,'6 4')
    c.text(517,32,'Equal estimates',17,MUTED,'start')
    for x0,key,method,color in [(70,'ppp_and_d','PPP&D',SEA),(416,'ppp','PPP',CLAY)]:
        x,y=scale(0,.20,x0,x0+260),scale(0,.20,340,80)
        c.heading(x0,66,method,color)
        for k in range(6):
            t=k*.04
            c.line(x(t),80,x(t),340,GRID,1)
            c.line(x0,y(t),x0+260,y(t),GRID,1)
            c.text(x0-10,y(t)+5,f'{t:.2f}',15,MUTED,'end')
            c.text(x(t),365,f'{t:.2f}',15,MUTED)
        c.line(x(0),y(0),x(.2),y(.2),MUTED,2,'6 4')
        for row in rows:
            a,b=row['simultaneous'],row[key]
            assert 0<a<.2 and 0<b<.2
            c.dot(x(a),y(b),3.9,color,PAPER,.65)
        diff=[abs(r[key]-r['simultaneous']) for r in rows]
        if key=='ppp':
            assert sum(v>.02 for v in diff)==40 and round(median(diff),4)==.0148
        else:
            assert max(diff)<.0006
    c.text(370,402,'Simultaneous estimate of the variance',19,INK,bold=True)
    c.save('joint-potency','joint-models')


def clocks():
    rows=records('clocks')
    c=Canvas(405,'Observed and simulated cumulative recurrences per participant under two clocks')
    c.text(28,31,'Mean cumulative events per participant',20,INK,'start',True)
    c.line(34,59,66,59,INK,3)
    c.text(76,65,'Observed',17,INK,'start')
    c.dot(200,59,5,SEA,SEA)
    c.dot(212,59,5,BLUE,BLUE)
    c.text(219,65,'Simulated median',17,MUTED,'start')
    c.box(416,50,14,17,FOAM,SEA,1)
    c.box(433,50,14,17,MIST,BLUE,1)
    c.text(456,65,'Central 90% of simulations',17,MUTED,'start')
    for x0,key,title,color,fill in [(56,'total','Total time',SEA,FOAM),(404,'gap','Gap time',BLUE,MIST)]:
        c.heading(x0,103,title,color)
        arm=[r for r in rows if r['clock']==key]
        assert len(arm)==8 and arm[-1]['observed']==1.25
        assert arm[-1]['median']==(3.375 if key=='total' else 2.5)
        x,y=scale(4,18,x0,x0+271),scale(0,7,339,115)
        for tick in (0,2,4,6):
            c.line(x(4),y(tick),x(18),y(tick),GRID,1)
            c.text(x0-11,y(tick)+6,tick,16,MUTED,'end')
        for t in (4,8,12,16,18):
            c.text(x(t),364,t,16,MUTED)
        # Plot intervals at the requested times only. The step function uses actual event times.
        steps=[(x(4),y(0))]
        last=0
        for r in arm:
            u=x(r['hour'])
            c.box(u-7,y(r['upper']),14,y(r['lower'])-y(r['upper']),fill,color,1.1,2)
            c.dot(u,y(r['median']),5,color,PAPER,1.3)
            steps.extend([(u,y(last)),(u,y(r['observed']))])
            last=r['observed']
        c.path(steps,INK,3.2)
    c.text(360,391,'Time (h)',18,INK,bold=True)
    c.save('joint-clocks','joint-models')


def assessments():
    rows=records('visits')
    assert len(rows)==60
    c=Canvas(460,'Initial hazard and growth coefficient for 60 studies with assessment intervals')
    c.heading(32,34,'Growth coefficient G (per hour)',INK)
    c.text(687,34,'Logarithmic scales',16,MUTED,'end')
    x0,y0=scale(log(.0025),log(.16),90,680),scale(log(.01),log(7),380,58)
    def x(v): return x0(log(v))
    def y(v): return y0(log(v))
    for t in (.01,.03,.1,.3,1,3,6):
        c.line(90,y(t),680,y(t),GRID,1)
        c.text(76,y(t)+5,label(t),16,MUTED,'end')
    for t in (.003,.005,.01,.02,.04,.08,.15):
        c.line(x(t),58,x(t),380,GRID,1)
        c.text(x(t),405,label(t),15,MUTED)
    for row in rows:
        assert row['G_upper']>row['G'] and row['H0_upper']<row['H0']
        assert all(abs(row[k]/row[k+'_reference']-1)<.00005 for k in ('G','H0'))
        for suffix in ('','_upper'):
            a,b=row['H0'+suffix],row['G'+suffix]
            assert .0025<a<.16 and .01<b<7
            if suffix:
                c.box(x(a)-4,y(b)-4,8,8,CLAY,PAPER,.65,1)
            else:
                c.dot(x(a),y(b),4.3,SEA,PAPER,.7)
    u,v=x(.08),y(.1)
    for stroke,width in [(PAPER,6),(INK,3)]:
        c.line(u-10,v,u+10,v,stroke,width)
        c.line(u,v-10,u,v+10,stroke,width)
    c.box(457,76,224,106,PAPER)
    c.box(469,89,10,10,CLAY)
    c.text(491,100,'Later visit',18,CLAY,'start',True)
    c.dot(474,127,5,SEA,SEA)
    c.text(491,133,'Visit interval',18,SEA,'start',True)
    c.line(468,160,480,160,INK,2.5)
    c.line(474,154,474,166,INK,2.5)
    c.text(491,166,'Generating values',17,INK,'start')
    c.text(379,441,'Initial hazard H₀ (per hour)',19,INK,bold=True)
    c.save('joint-assessments','joint-models')


def decoding():
    rows=records('states')
    assert len(rows)==24 and round(sum(r['smoothed'] for r in rows),3)==6.124
    c=Canvas(488,'Weekly counts and conditional cluster probabilities at 24 observed visits')
    x=scale(1,26,77,680)
    a,b=scale(0,16,180,60),scale(0,1,417,255)
    c.heading(25,32,'Weekly count',INK)
    c.box(421,16,22,16,SAND)
    c.text(453,30,'Missing assessment',17,MUTED,'start')
    c.heading(25,223,'Probability of a cluster',INK)
    c.dot(415,216,5,PAPER,CLAY,2.5)
    c.text(430,222,'Filtered',17,CLAY,'start',True)
    c.dot(551,216,5,SEA,SEA,1)
    c.text(567,222,'Smoothed',17,SEA,'start',True)
    for low,high,ticks,y in [(0,16,[0,8,16],a),(0,1,[0,.25,.5,.75,1],b)]:
        c.box(x(6.5),y(high),x(8.5)-x(6.5),y(low)-y(high),SAND)
        for t in ticks:
            c.line(x(1)-10,y(t),x(26)+10,y(t),GRID,1)
            c.text(53,y(t)+5,label(t),16,MUTED,'end')
    for t in [1,4,7,10,13,17,20,23,26]:
        c.text(x(t),445,t,16,MUTED)
    for r in rows:
        u=x(r['week'])
        if r['count']:
            c.box(u-6,a(r['count']),12,a(0)-a(r['count']),MUTED,r=2)
        else:
            c.text(u,a(0)-6,'0',15,MUTED)
        f,s=b(r['filtered']),b(r['smoothed'])
        c.line(u,f,u,s,INK,2)
        c.dot(u,f,6.4,PAPER,CLAY,2.1)
        c.dot(u,s,4.1,SEA,PAPER,.8)
    c.text(370,474,'Week',18,INK,bold=True)
    c.save('joint-decoding','joint-models')


def items():
    from math import exp
    p, = records('items')
    c = Canvas(400,'Item response probabilities conditional on disability')
    c.heading(24,33,'Probability of an error')
    c.heading(377,33,'Probability of each language rating')
    grid = [i/40 for i in range(-120,161)]
    logistic = lambda z: 1/(1+exp(-z))
    y = scale(0,1,326,100)
    for left in (58,405):
        x = scale(-3,4,left,left+278)
        for t in range(-3,5):
            c.line(x(t),100,x(t),326,GRID,1)
            c.text(x(t),350,label(t),16,MUTED)
        for t in (0,.25,.5,.75,1):
            c.line(left,y(t),left+278,y(t),GRID,1)
            c.text(left-9,y(t)+5,label(t),15,MUTED,'end')
        if left==58:
            for offset,item,name,color,dash in [(0,'ORI','Orientation',SEA,''),(156,'NAM','Naming',CLAY,'7 4')]:
                a,b = p['A_'+item],p['B_'+item]
                c.line(left+offset,67,left+offset+25,67,color,3,dash)
                c.text(left+offset+31,73,name,16,color,'start',True)
                c.path([(x(d),y(logistic(a*(d-b)))) for d in grid],color,3,dash)
                c.dot(x(b),y(.5),5,PAPER,color,2.5)
        else:
            cuts = [p['C1_LNG']]
            cuts.append(cuts[-1]+p['D2_LNG'])
            cuts.append(cuts[-1]+p['D3_LNG'])
            def probabilities(d):
                cumulative = [0]+[logistic(t-p['A_LNG']*d) for t in cuts]+[1]
                return [b-a for a,b in zip(cumulative,cumulative[1:])]
            for d in grid:
                assert min(probabilities(d))>=0 and abs(sum(probabilities(d))-1)<1e-12
            for j,(color,dash) in enumerate([(INK,''),(SEA,'7 4'),(BLUE,'2 4'),(CLAY,'10 3 2 3')]):
                a=left+72*j
                c.line(a,67,a+28,67,color,3,dash)
                c.text(a+36,73,str(j+1),17,color,'start',True)
                c.path([(x(d),y(probabilities(d)[j])) for d in grid],color,3,dash)
    c.text(360,386,'Disability in baseline standard deviations',18,INK,bold=True)
    c.save('joint-items','joint-models')


def item_checks():
    with (EX/'joint/item-checks.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==12
    c = Canvas(362,'Two item proportions and the median total at the same four visits')
    c.dot(42,28,5,CLAY,CLAY)
    c.text(55,34,'Observed',17,CLAY,'start',True)
    c.line(186,28,232,28,FOAM,10)
    c.line(209,20,209,36,SEA,3)
    c.text(244,34,'Simulated median and central 90% interval',17,SEA,'start')
    for j,(key,title) in enumerate([('nam','Naming error'),('lng','Language ≥ 3'),('total','Median total')]):
        left=53+j*235
        x=scale(0,3,left+15,left+159)
        maximum=10 if j==2 else 1
        y=scale(0,maximum,280,98)
        c.heading(left,77,title)
        for tick in range(6):
            v=maximum*tick/5
            c.line(left,y(v),left+176,y(v),GRID,1)
            c.text(left-8,y(v)+5,label(v),15,MUTED,'end')
        points=[r for r in rows if r['item']==key]
        assert [int(r['year']) for r in points]==[0,1,2,3]
        for t,r in enumerate(points):
            low,mid,high,obs=[float(r[k]) for k in ('lower','median','upper','observed')]
            assert 0<=low<=mid<=high<=maximum and 0<=obs<=maximum
            c.line(x(t),y(low),x(t),y(high),FOAM,14)
            c.line(x(t)-11,y(mid),x(t)+11,y(mid),SEA,3)
            c.dot(x(t),y(obs),5.8,CLAY,PAPER,1.4)
            c.text(x(t),304,str(t),16,MUTED)
    c.text(360,343,'Years since baseline',18,INK,bold=True)
    c.save('joint-item-checks','joint-models')
