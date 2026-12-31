"""Redraw the Chapter 14 checks from saved MANTRA results and oral study visits."""
import json
from pathlib import Path
import sys
from math import exp
from statistics import median, stdev
from profile_checks import TIMES, LIMIT, observed, crossings, duration, verify, interval

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'illustrations'))
from draw import Canvas, INK, SEA, CLAY, BLUE, PAPER, FOAM, MIST, SAND, GRID, MUTED, scale, series


def summarize(report):
    rows = []
    assert report['replicates'] == 200 and len(report['strata']) == 1
    for b in report['strata'][0]['bins']:
        assert b['records'] == 30 and b['simulated_absent'] == 0
        for obs, sim in zip(b['observed'], b['simulated'], strict=True):
            assert sim['probability'] == obs['probability'] and sim['defined_replicates'] == 200
            rows.append([b['x'], obs['probability'], round(obs['value'], 6),
                         *[round(sim[k], 6) for k in ('lower', 'median', 'upper')]])
    assert len(rows) == 18
    return rows


COLORS = [BLUE, SEA, CLAY]
FILLS = [MIST, FOAM, SAND]


def density(values):
    # Scott bandwidth in mg/L. A separate peak normalization preserves narrow ridges.
    h = stdev(values)*len(values)**(-.2)
    grid = series(min(values)-3*h, max(values)+3*h, 144)
    weights = [sum(exp(-.5*((x-v)/h)**2) for v in values) for x in grid]
    peak = max(weights)
    return [(x, w/peak) for x, w in zip(grid, weights)]


def predictive(rows, data):
    c = Canvas(778, 'Visit percentiles and the distributions across simulated studies')
    c.heading(24, 32, 'Concentration (mg/L)')
    for x, p, color in zip([355, 477, 607], ['10th', 'Median', '90th'], COLORS):
        c.line(x,26,x+28,26,color,3)
        c.dot(x+14,26,5,color)
        c.text(x+38,32,p,17,color,'start',True)
    x, y = scale(0,12,63,679), scale(0,3.3,308,79)
    c.dot(31,59,2.5,'#8c9da0',width=0)
    c.text(42,65,'Sample',16,MUTED,'start')
    c.line(136,59,166,59,INK,2)
    c.dot(151,59,5,INK)
    c.text(176,65,'Observed percentile',16,INK,'start')
    c.box(364,50,40,18,FOAM)
    c.line(364,59,404,59,SEA,2,'5 5')
    c.text(413,65,'Simulated median and central 90%',16,INK,'start')
    for tick in range(7):
        t = tick/2
        c.line(x(0),y(t),x(12),y(t))
        c.text(48,y(t)+5,f'{t:g}',16,MUTED,'end')
    for t in TIMES:
        c.text(x(t),330,f'{t:g}',16,MUTED)
    c.text(370,353,'Time after dose (h)',17)
    for k in range(3):
        group = rows[k::3]
        band = [(x(r[0]), y(r[3])) for r in group]+[(x(r[0]), y(r[5])) for r in reversed(group)]
        c.path(band,'none',0,fill=FILLS[k])
    for profile in observed():
        for t, v in zip(TIMES, profile):
            c.dot(x(t),y(v),2,'#8c9da0',width=0)
    for k, color in enumerate(COLORS):
        group = rows[k::3]
        c.path([(x(r[0]),y(r[4])) for r in group],color,1.7,'5 5')
        c.path([(x(r[0]),y(r[2])) for r in group],color,2.2)
        for r in group:
            c.dot(x(r[0]),y(r[2]),4.6,color,PAPER,1.3)
    c.line(24,370,696,370)
    c.heading(24,400,'Percentiles across simulated studies')
    c.line(469,394,489,394,INK,2)
    c.dot(479,394,5,INK)
    c.text(498,400,'Observed percentile',16,INK,'start')
    x = scale(0,3.3,77,689)
    for i in range(7):
        t = i/2
        c.line(x(t),421,x(t),719,GRID,1)
        c.text(x(t),743,f'{t:g}',16,MUTED)
    for j, t in enumerate(TIMES):
        base = 464+j*51
        c.text(62,base+4,f'{t:g} h',16,MUTED,'end')
        c.line(x(0),base,x(3.3),base,GRID,1)
        for k, color in enumerate(COLORS):
            i = j*3+k
            ridge = [(x(v),base-40*w) for v,w in density(data['ridges'][i])]
            c.code.append('<g fill-opacity=".82">')
            c.path(ridge,color,1.6,fill=FILLS[k])
            c.code.append('</g>')
        for k,color in enumerate(COLORS):
            pos = x(rows[3*j+k][2])
            c.line(pos,base,pos,base-26,color,2.2)
            c.dot(pos,base-26,4.9,color,PAPER,1.4)
    c.text(370,768,'Concentration (mg/L)',17)
    c.save('predictive','diagnostics')


def nca(data):
    c = Canvas(542, 'Study medians and profile ranks for sampled peak concentration and time')
    c.heading(24,32,'Studies per bin')
    c.line(250,25,250,35,CLAY,3)
    c.text(262,35,'Observed',16,CLAY,'start')
    c.line(360,29,400,29,SEA,4)
    c.dot(380,29,6,SEA)
    c.text(410,35,'Simulated median and central 90%',16,SEA,'start')
    for j, (name,title,domain,ticks,levels) in enumerate([
            ('cmax','Peak concentration (mg/L)',(2.73,2.95),[2.75,2.8,2.85,2.9],[0,10,20,30,40]),
            ('tmax','Time of peak (h)',(0,4),[0,1,2,3,4],[0,50,100,150,200])]):
        d = data[name]
        a,b = 63+j*342,335+j*342
        c.text((a+b)/2,68,title,17,INK,bold=True)
        x,y = scale(*domain,a,b),scale(0,levels[-1],218,90)
        for level in levels:
            c.line(a,y(level),b,y(level),GRID,1)
            c.text(a-9,y(level)+5,level,15,MUTED,'end')
        for tick in ticks:
            c.text(x(tick),260,f'{tick:g}',16,MUTED)
        for l,r,n in zip(d['bins'],d['bins'][1:],d['counts']):
            c.box(x(l),y(n),x(r)-x(l),218-y(n),'#86b9b4',PAPER,1)
        lo,mid,hi = interval(d['medians'])
        fn = max if j==0 else lambda profile: TIMES[profile.index(max(profile))]
        q = dict(observed=median(map(fn,observed())), lower=lo, upper=hi, median=mid)
        c.line(x(q['observed']),83,x(q['observed']),220,CLAY,3)
        c.line(x(q['lower']),232,x(q['upper']),232,SEA,4)
        c.dot(x(q['median']),232,6,SEA)
        x = scale(0,1,a,b)
        top = 5 if j==0 else 30
        y = scale(0,top,481,361)
        for n in range(0,top+1,top//5):
            c.line(a,y(n),b,y(n),GRID,1)
            c.text(a-9,y(n)+5,n,15,MUTED,'end')
        for i, n in enumerate(d['rank_counts']):
            if n:
                c.box(x(i/10),y(n),x(.1)-x(0),481-y(n),'#86a8ce',PAPER,1)
        for tick in [0,.25,.5,.75,1]:
            c.text(x(tick),505,int(100*tick),16,MUTED)
        c.text((a+b)/2,344,['Peak concentration','Time of peak'][j],17,INK,bold=True)
    c.line(24,276,696,276)
    c.heading(24,306,'Participants per bin')
    c.text(697,306,'One rank per participant',16,MUTED,'end')
    c.text(370,531,'Percentile among 200 simulations of the same schedule',17)
    c.save('peak-checks','diagnostics')


def exposure(data):
    c = Canvas(548,'Two sampled peaks and the time above 2.5 mg/L')
    c.heading(24,33,'Concentration (mg/L)')
    x,y = scale(.5,4,65,676),scale(1.8,3.1,188,54)
    for v in [2,2.5,3]:
        c.line(65,y(v),676,y(v),MUTED if v==LIMIT else GRID,1.6,'5 5' if v==LIMIT else '')
        c.text(53,y(v)+5,f'{v:g}',16,MUTED,'end')
    for j, (i,color) in enumerate([(0,BLUE),(7,CLAY)]):
        profile = observed()[i]
        a,b = crossings(profile)
        c.path([(x(t),y(v)) for t,v in zip(TIMES[:4],profile[:4])],color,2.6,'7 5' if j else '')
        for t,v in zip(TIMES[:4],profile[:4]):
            c.dot(x(t),y(v),5,color if not j else PAPER,color,2)
        base = 235+j*28
        c.text(487+j*105,33,f'P{i+1:02}',17,color,'start',True)
        c.line(450+j*105,27,478+j*105,27,color,2.6,'7 5' if j else '')
        for t in [a,b]:
            c.line(x(t),y(LIMIT),x(t),base,color,1.3,'3 4')
            c.dot(x(t),y(LIMIT),4,color,PAPER,1)
        c.line(x(a),base,x(b),base,color,5)
        c.text(636,base+5,f'{duration(profile):.3f} h',16,color,'start',True)
        c.text(85,base+5,f'P{i+1:02}',16,color,'end',True)
    for t in TIMES[:4]:
        c.text(x(t),207,f'{t:g}',16,MUTED)
    c.text(385,293,'Time after dose (h)',17)
    c.line(24,310,696,310)
    c.heading(24,340,'Study percentiles')
    c.dot(259,334,5,CLAY)
    c.text(271,340,'Observed',16,CLAY,'start')
    c.line(368,334,408,334,SEA,4)
    c.dot(388,334,6,SEA)
    c.text(418,340,'Simulated median and central 90%',16,SEA,'start')
    for j, (name,title,domain,ticks) in enumerate([
            ('peak','Peak concentration (mg/L)',(2.5,3.15),[2.5,2.7,2.9,3.1]),
            ('duration','Time above 2.5 mg/L (h)',(.9,3.3),[1,1.5,2,2.5,3])]):
        a,b = 92+315*j,362+315*j
        x = scale(*domain,a,b)
        c.text((a+b)/2,380,title,17,INK,bold=True)
        for v in ticks:
            c.line(x(v),395,x(v),507,GRID,1)
            c.text(x(v),531,f'{v:g}',16,MUTED)
        for k,q in enumerate(data[name]['quantiles']):
            base = 409+42*k
            if j==0:
                c.text(72,base+5,['10th','Median','90th'][k],16,INK,'end')
            c.line(x(q['lower']),base,x(q['upper']),base,SEA,4)
            c.dot(x(q['median']),base,6,SEA)
            c.dot(x(q['observed']),base-11,6,CLAY)
    c.save('peak-duration','diagnostics')


if __name__ == '__main__':
    rows = json.loads((here/'percentiles.json').read_text())
    data = json.loads((here/'profile-evidence.json').read_text())
    verify(data, rows)
    predictive(rows, data)
    nca(data)
    exposure(data)
