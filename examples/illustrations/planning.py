"""Sampling calendars, fitted bands, two-objective choices and decision loss."""
from draw import Canvas, data, scale, SEA, CLAY, INK, MUTED, BLUE, GRID, PAPER, FOAM, GOLD


def limits():
    d = data('planning/studies.json')['sparse']
    c = Canvas(296,'Three samples per participant under a common assay limit')
    x = scale(0,24,162,470)
    c.heading(22,32,'Sampling times (h)')
    for u,s in [(544,'Below limit'),(650,'Converged')]:
        c.text(u,32,s,16,INK,bold=True)
    for t in range(0,25,4):
        c.line(x(t),54,x(t),234,GRID,1,'3 4')
        c.text(x(t),254,t,15,MUTED)
    for y,k,label,color in [(83,'baseline','Conventional',BLUE),(144,'ignoring','Limit omitted',CLAY),
                             (205,'selected','Limit supplied',SEA)]:
        r = d[k]
        counts = r['counts']
        c.text(22,y+5,label,16,color,'start',True)
        c.line(x(0),y,x(24.1),y,GRID)
        for j,t in enumerate(r['hours']):
            v = y+(-6 if j==0 else 6) if k=='ignoring' and j<2 else y
            c.dot(x(t),v,5.7,color,PAPER,1.1)
        c.text(544,y+6,f"{r['fraction']:.1%}",18,color,bold=True)
        c.text(650,y+6,f"{counts['converged']} / {counts['requested']}",18,color,bold=True)
    c.text(360,282,'All simulated studies use the same reporting limit of 0.292 mg/L.',16,MUTED)
    c.save('assay-schedules','experimental-design')


def bands():
    b = data('planning/decisions.json')['bands']
    weights = sorted(r['value'] for r in data('planning/decision_oral.events.json')['records']
                     if r['kind']=='covariate_value' and r['covariate']=='WT')
    c = Canvas(302,'Amounts assigned to the twelve simulated participants')
    c.heading(22,31,'Amount per dose (mg)')
    c.dot(458,25,5,SEA)
    c.text(471,31,'Simulated participant',16,INK,'start')
    x,y = scale(4,72,70,684),scale(10,40,217,79)
    for a in b['values']:
        c.line(70,y(a),684,y(a),GRID,1)
        c.text(48,y(a)+6,int(a),16,MUTED,'end')
    edges = [4,*b['cutpoints'],72]
    for i,(lo,hi,a,n) in enumerate(zip(edges,edges[1:],b['values'],b['band_sizes'])):
        if i:
            c.line(x(lo),55,x(lo),238,CLAY,1.2,'4 4')
            c.text(x(lo),257,int(lo),16,CLAY,bold=True)
        c.line(x(lo),y(a),x(hi)-2,y(a),SEA,3)
        group = [v for v in weights if lo<=v<hi]
        assert len(group)==n
        for w in group:
            c.dot(x(w),y(a),6,SEA)
        c.text(x((lo+hi)/2),y(a)-14,f'n = {n}',15,INK,bold=True)
    for w in [6,55,70]:
        c.text(x(w),257,w,16,MUTED)
    c.text(377,286,'Weight (kg)',17,INK)
    c.save('decision-bands','dose-selection')


def frontier():
    d = data('planning/decisions.json')
    c = Canvas(373,'Root mean square log error for each of two groups')
    x,y = scale(0,2.2,68,680),scale(0,1.6,303,68)
    c.heading(20,31,'HEAVY group error')
    for i,(t,color) in enumerate([('Pareto front',SEA),('Dominated',MUTED)]):
        u = 376+i*163
        c.dot(u,25,5,SEA if not i else PAPER,color,1.6)
        c.text(u+13,31,t,16,color,'start',True)
    for t in (0,.5,1,1.5,2):
        c.line(x(t),68,x(t),303,GRID,1)
        c.text(x(t),325,f'{t:g}',15,MUTED)
    for t in (0,.5,1,1.5):
        c.line(68,y(t),680,y(t),GRID,1)
        c.text(54,y(t)+5,f'{t:g}',15,MUTED,'end')
    for i,(a,u,v) in enumerate(d['pairs']):
        if v>1.6:
            continue
        ok = i in d['front']
        c.dot(x(u),y(v),5 if ok else 4,SEA if ok else PAPER,PAPER if ok else MUTED,1.4)
        if a in (10,14,24,42,50,120):
            dx,dy = {10:(21,0),14:(-18,-12),24:(17,-2),42:(-6,24),50:(10,24),120:(-7,-13)}[a]
            c.text(x(u)+dx,y(v)+dy,f'{int(a)} mg',15,SEA if ok else MUTED,'end' if dx<0 else 'start',True)
    c.text(681,350,'LIGHT group error',17,INK,'end',True)
    c.text(22,350,'Amounts below 10 mg lie above the panel.',15,MUTED,'start')
    c.save('decision-front','dose-selection')


def rounding():
    d = data('planning/decisions.json')
    c = Canvas(292,'Frequency of selection and cost of a common dose')
    c.heading(27,33,'Best in each draw')
    c.heading(385,33,'Mean squared log error')
    c.text(27,60,'Each dot represents one draw.',15,MUTED,'start')
    c.text(385,60,'One amount for all 20 draws',15,MUTED,'start')
    costs = dict(d['squared']['costs'])
    for y,a in zip([106,166,226],[70,75,80]):
        color = SEA if a==d['squared']['common'] else BLUE
        c.text(27,y+6,f'{a} mg',18,color,'start',True)
        n = d['squared']['optima'].count(a)
        for i in range(n):
            c.dot(115+i*21,y,7,color)
        c.text(334,y+6,n,18,color,bold=True)
        c.box(385,y-8,21500*costs[a],16,color,r=3)
        c.text(687,y+6,f'{costs[a]:.6f}',17,color,'end',True)
    c.line(385,82,385,247,INK,1)
    c.text(360,275,'The 75 mg and 80 mg choices tie in frequency. The lower average loss is at 75 mg.',16,INK)
    c.save('decision-loss','dose-selection')
