"""Draw fitted conditional scatter, population quantiles and standardized EBE comparisons."""
import json
from math import asinh, exp, sinh
from pathlib import Path
from statistics import NormalDist
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'illustrations'))
from draw import Canvas, scale, series, SEA, CLAY, BLUE, MUTED, INK, FOAM, SAND, GRID

fits=json.loads((HERE/'results.json').read_text())
q=NormalDist().inv_cdf


def response():
    c=Canvas(422,'Observed concentrations and conditional residual ranges in the two fits')
    c.text(26,32,'Observed concentration (mg/L)',18,INK,'start',True)
    for left,key,title,color,fill in [(54,'additive','Shape held at 1',CLAY,SAND),
                                      (406,'free','Shape estimated',SEA,FOAM)]:
        fit=fits[key]
        lam,s=(fit['parameters'][k] for k in ('LAMBDA','SIGMA_TBS'))
        x=scale(0,5.8,left,left+284)
        y=scale(-.65,6.8,354,90)
        c.heading(left,67,title,color)
        points=fit['pairs']
        assert len(points)==192 and all(0<a<5.8 and 0<b<6.8 for a,b in points)
        def bound(a,p):
            return (a**lam+lam*s*q(p))**(1/lam)
        if key=='free':
            assert round(bound(.25,.05),3)==.153 and round(bound(3,.95),2)==3.73
        grid=series(min(a for a,b in points),max(a for a,b in points))
        ribbon=[(x(a),y(bound(a,p))) for seq,p in [(grid,.05),(grid[::-1],.95)] for a in seq]
        c.path(ribbon+[ribbon[0]],'none',0,fill=fill)
        for v in range(0,7,2):
            c.line(left,y(v),left+284,y(v),GRID,1)
            c.text(left-16,y(v)+5,v,15,MUTED)
        for v in range(6):
            c.text(x(v),376,v,15,MUTED)
        c.line(x(0),y(0),x(5.8),y(5.8),INK,1.6,'6 5')
        for a,b in points:
            c.dot(x(a),y(b),2.4,color,'none',0)
    c.text(360,405,'Individual prediction (mg/L)',18)
    c.save('tbs-scatter','observation-models')


def population():
    c=Canvas(308,'Clearance at three population percentiles in the skewed study')
    x=scale(0,27,201,688)
    c.heading(22,32,'Population clearance (L/h)')
    for k in range(0,26,5):
        c.line(x(k),64,x(k),257)
        c.text(x(k),280,k,16,MUTED)
    c.text(695,32,'5th    /    50th    /    95th percentile',16,MUTED,'end')
    for i,(key,label,color) in enumerate([(None,'Generating model',BLUE),
                                           ('skew-plain','Lognormal fit',CLAY),
                                           ('skew','Sinh–arcsinh fit',SEA)]):
        if key:
            row=fits[key]
            p=row['parameters']
            cl,sd,e,d=p['CL'],row['population_sd'],p.get('ETA_CL_EPSILON',0),p.get('ETA_CL_DELTA',1)
        else:
            cl,sd,e,d=4,.3,.4,.7
        values=[cl*exp(sinh((asinh(sd*q(prob))+e)/d)) for prob in (.05,.5,.95)]
        assert values[2]<27 and round(values[1],2)==[7.31,7.55,6.94][i]
        y=94+72*i
        c.text(22,y+6,label,17,color,'start',True)
        c.line(x(values[0]),y,x(values[-1]),y,color,3)
        for j,v in enumerate(values):
            c.dot(x(v),y,8 if j==1 else 5,color)
            c.text(x(v),y-17,f'{v:.2f}',16,INK,bold=j==1)
    c.save('clearance-quantiles','random-effects')


def diagnostic():
    c=Canvas(639,'Standardized conditional modes against standard normal quantiles')
    c.text(24,28,'Ordered estimate / population SD',18,INK,'start',True)
    for i,(key,title) in enumerate([('skew-plain','A   Lognormal'),('skew','A   Sinh–arcsinh'),
                                    ('tail-plain','B   Lognormal'),('tail','B   Heavy-tail polynomial')]):
        left=57+(i%2)*350
        top=83+(i//2)*275
        x=scale(-3,3,left,left+272)
        y=scale(-3,3.5,top+200,top)
        color=CLAY if i%2==0 else SEA
        c.heading(left,top-19,title,color)
        for v in [-2,0,2]:
            c.line(x(-3),y(v),x(3),y(v),GRID,1)
            c.text(left-12,y(v)+5,v,15,MUTED,'end')
            c.text(x(v),top+222,v,15,MUTED)
        c.line(x(-3),y(-3),x(3),y(3),INK,1.5,'6 4')
        values=fits[key]['standardized']
        assert len(values)==150 and -3<min(values)<=max(values)<3.5
        for j,value in enumerate(values):
            c.dot(x(q((j+.5)/len(values))),y(value),2.6,color,'none',0)
    c.text(360,619,'Standard normal quantile',18)
    c.save('shape-qq','diagnostics')


if __name__=='__main__':
    population()
    response()
    diagnostic()
