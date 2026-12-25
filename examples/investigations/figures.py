"""Render the numerical comparisons for print and HTML using only the standard library."""
import sys
from math import exp
from check import here, json, slice_points, designs

ink,teal,blue,rust,grid='#133747','#00675f','#36529b','#984521','#d6dfdc'
out=[]


def begin(height):
    out.clear()
    out.extend([f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{height}" viewBox="0 0 720 {height}">',
                '<rect width="100%" height="100%" rx="7" fill="#f9f8f3"/>',
                f'<g font-family="sans-serif" font-size="16" fill="{ink}">'])


def label(x,y,s,anchor='middle',color=ink):
    out.append(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}">{s}</text>')


def line(points,color=grid,width=1):
    xy=' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
    out.append(f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"/>')


def dot(x,y,color):
    out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="{color}" stroke="#fff"/>')


def save(name):
    path=here.parents[1]/'assets'/(name+'.svg')
    text='\n'.join(out+['</g>','</svg>',''])
    if '--write' in sys.argv:
        path.write_text(text)
    assert path.read_text()==text, f'Stale illustration: {name}'


begin(337)
label(22,30,'Negative log likelihood at fixed residual SD (0.198 mg/L)','start')
def x(q):
    return 78+q*6500
def y(nll):
    return 52+(-nll-30)*4
for v in range(-30,-81,-10):
    line([(78,y(v)),(663,y(v))])
    label(66,y(v)+5,str(v),'end')
for j in range(10):
    label(x(j/100),278,f'{j/100:.2f}')
# The first two points are visually indistinguishable at this scale.
points=[(x(q),y(v)) for q,v in slice_points]
line(points,teal,2)
for a,b in points:
    dot(a,b,teal)
label(x(.04),y(-78.91)-15,'−78.91','middle',ink)
label(370,314,'Variance of log clearance')
save('boundary-slice')

traces=json.loads((here/'clearance.json').read_text())
begin(435)
for chain,color in enumerate((teal,rust)):
    a=395+145*chain
    line([(a,25),(a+28,25)],color,2)
    label(a+35,30,'Chain '+str(chain+1),'start',color)
label(19,30,'Typical clearance (L/h)','start')
for index,(key,title) in enumerate([('nuts','NUTS'),('metropolis-gibbs','Metropolis within Gibbs')]):
    top=72+171*index
    label(71,top-8,title,'start')
    for v in [4.4,4.8,5.2,5.6]:
        yy=top+(5.6-v)*103
        line([(72,yy),(688,yy)])
        label(59,yy+5,v,'end')
    for chain,color in zip(traces[key],(teal,rust),strict=True):
        assert len(chain)==100
        line([(72+i*616/99,top+(5.6-exp(x))*103) for i,x in enumerate(chain)],color,1.6)
for k in [1,20,40,60,80,100]:
    label(72+(k-1)*616/99,393,k)
label(369,421,'Retained draw')
save('clearance-chains')

begin(315)
label(22,30,'Sampling times after the oral dose (hours)','start')
def at(t):
    return 220+30*t
for tick in range(0,16,3):
    line([(at(tick),56),(at(tick),265)])
    label(at(tick),291,tick)
for i,(key,title) in enumerate([('local','Local'),('average','Mean log determinant'),
        ('pooled','Mean information'),('minimum','Minimum efficiency'),('tail','Lower quarter')]):
    yy=70+i*45
    label(22,yy+5,title,'start')
    line([(at(0),yy),(at(15),yy)])
    for j,t in enumerate(designs[key][0]):
        dot(at(t),yy,[teal,blue,rust][j])
save('design-schedules')
