"""Step counts for the six samples from the same participant at four absorption rates."""
from pathlib import Path
import json
import math
import sys

here = Path(__file__).resolve().parent
study = json.loads((here/'results.json').read_text())
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 810 436" width="810" height="436">',
       '<rect width="810" height="436" fill="#fafbf8"/>',
       '<g font-family="Arial, sans-serif" font-size="18" fill="#133848">']


def text(x,y,s,anchor='middle',ink='#133848',bold=400):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{ink}" font-weight="{bold}">{s}</text>')


def y(n):
    return round(356-141*math.log10(n/30),2)


text(88,30,'Steps to 12 h  ·  logarithmic scale','start',bold=600)
for n in (40,100,300,1000,3000):
    text(72,y(n)+6,f'{n:,}','end')
    svg.append(f'<path d="M88 {y(n)}H581" stroke="#ccdad8"/>')
xs = [98,255,412,569]
for x,rate in zip(xs,study['rates']):
    text(x,382,f'{rate:,}')
text(333,419,'Absorption rate constant (1/h)')
for name,color,offset,dash in [('tsit45','#a9471b',-6,'none'),('vern7_jet','#006b66',7,'7 4'),
                               ('esdirk34','#7d5485',-2,'3 4'),('bdf','#163d5c',5,'none')]:
    values = [v['steps'] for v in study['solvers'][name]]
    points = [(x,y(n)) for x,n in zip(xs,values)]
    path = ' '.join(f'{x},{v}' for x,v in points)
    svg.append(f'<path d="M{path}" fill="none" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}"/>')
    for x,v in points:
        svg.append(f'<circle cx="{x}" cy="{v}" r="5" fill="{color}" stroke="white"/>')
    text(xs[0]+8,points[0][1]-10,str(values[0]),'start',color)
    level = points[-1][1]+offset
    text(592,level+6,name,'start',color,600)
    text(785,level+6,f'{values[-1]:,}','end',color,600)
result = '\n'.join(svg+['</g></svg>',''])
path = here.parents[1]/'assets/solver-steps.svg'
if sys.argv[1:] == ['--write']:
    path.write_text(result)
else:
    assert path.read_text()==result
