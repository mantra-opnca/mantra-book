"""Typical curves from the checked oral fits and medians of the six cross sections."""
import json
from math import exp
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'illustrations'))
from draw import Canvas, scale, series, SEA, CLAY, INK, PAPER


def concentration(t, p):
    k = p['CL']/p['V']
    a = p['KA']
    return 100/p['V']*a/(a-k)*(exp(-k*t)-exp(-a*t))


def draw():
    fits = json.loads((HERE/'results.json').read_text())
    records = json.loads((HERE.parent/'oral/events.json').read_text())['records']
    doses = [r for r in records if r['kind']=='dose']
    assert len(doses)==30 and all(r['amount']==100 and r['time']==0 for r in doses)
    times = [.5,1,2,4,8,12]
    points = []
    for t in times:
        observations = [r['value'] for r in records if r['time']==t and r['kind']=='observation']
        assert len(observations)==30
        points.append((t,median(observations)))
    assert round(points[0][1],2)==1.92 and round(points[2][1],2)==2.84
    c = Canvas(400,'Typical predictions with absorption estimated or held at one per hour')
    c.heading(26,32,'Concentration (mg/L)')
    x, y = scale(0,12,56,685), scale(0,3.25,328,68)
    for i in range(4):
        c.line(x(0),y(i),x(12),y(i))
        c.text(38,y(i)+6,i,16)
    for i in range(0,13,2):
        c.text(x(i),352,i,16)
    c.text(370,383,'Time after dose (h)')
    for key,color,style,left,label in [('base',SEA,'',272,'Estimated'),('fixed',CLAY,'7 5',445,'Held')]:
        c.line(left,26,left+40,26,color,3,style)
        c.text(left+48,32,label,16,color,'start',True)
        c.path([(x(t),y(concentration(t,fits[key]))) for t in series(0,12,480)],color,3,style)
    c.dot(579,26,5,INK)
    c.text(593,32,'Median',16,INK,'start',True)
    for t,m in points:
        c.dot(x(t),y(m),5,INK,PAPER,1.6)
    c.save('absorption-builds','model-language')


if __name__=='__main__':
    draw()
