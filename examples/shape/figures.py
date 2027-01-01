"""Draw fitted conditional scatter, population quantiles and standardized EBE comparisons."""
import json
from math import asinh, exp, expm1, sinh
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
    c=Canvas(482,'Population clearance estimates and errors in two simulated studies')
    x=scale(-30,30,397,679)
    c.heading(21,32,'Population clearance (L/h)',INK)
    c.text(538,32,'Error in the percentile (%)',17,INK,bold=True)
    for panel,(key,title,shape,eps,delta) in enumerate([
            ('asymmetry','Asymmetric log clearance','Box–Cox',.5,1),
            ('skew','Asymmetric log clearance with heavier tails','Sinh–arcsinh',.4,.7)]):
        top=70+panel*202
        c.heading(21,top,title,BLUE)
        for pos,text,color in [(55,'Centile',MUTED),(134,'True',INK),(220,'Lognormal',CLAY),(324,shape,SEA)]:
            c.text(pos,top+33,text,16,color,bold=True)
        for t in range(-30,31,15):
            c.line(x(t),top+44,x(t),top+162,INK if t==0 else GRID,1.5)
            c.text(x(t),top+33,str(t).replace('-','−'),15,MUTED)
        plain,fit=fits[key+'-plain'],fits[key]
        pars=fit['parameters']
        for i,prob in enumerate((.05,.5,.95)):
            z=q(prob)
            target=4*exp(sinh((asinh(.3*z)+eps)/delta))
            base=plain['parameters']['CL']*exp(plain['population_sd']*z)
            u=fit['population_sd']*z
            if key=='asymmetry':
                lam=pars['ETA_CL_LAMBDA']
                effect=expm1(lam*u)/lam if lam else u
            else:
                effect=sinh((asinh(u)+pars['ETA_CL_EPSILON'])/pars['ETA_CL_DELTA'])
            alt=pars['CL']*exp(effect)
            assert [round(v,2) for v in (target,base,alt)]==[
                [[4.10,4.04,4.22],[6.74,7.00,6.85],[12.48,12.13,12.54]],
                [[3.59,2.62,3.14],[7.31,7.55,6.94],[19.87,21.73,24.45]]
            ][panel][i]
            y=top+63+40*i
            c.text(55,y+6,['5th','50th','95th'][i],17,MUTED)
            for pos,v,col in [(134,target,INK),(220,base,CLAY),(324,alt,SEA)]:
                c.text(pos,y+6,f'{v:.2f}',18,col)
            a,b=[x(100*(v/target-1)) for v in (base,alt)]
            c.line(a,y,b,y,MUTED,2)
            c.dot(a,y,6,CLAY,CLAY,0)
            c.dot(b,y,6,SEA,SEA,0)
    c.text(x(-15),463,'Underestimate',15,MUTED)
    c.text(x(15),463,'Overestimate',15,MUTED)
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
