from html import escape
from math import exp
import sys

from pathlib import Path
import json
ROOT = Path(__file__).resolve().parent

RESULTS = json.loads((ROOT/'results.json').read_text())
INK, SEA, CLAY, GREY, RULE = '#123448', '#00736e', '#b54a26', '#465f72', '#cbdad9'
parts = []


def start(height):
    parts[:] = [f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="{height}" '
                f'viewBox="0 0 800 {height}"><rect width="800" height="{height}" fill="#fafbf8"/>']


def label(x, y, text, color=INK, size=18, anchor='start', weight=400):
    parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                 f'font-family="Arial, sans-serif" text-anchor="{anchor}" '
                 f'font-weight="{weight}">{escape(str(text))}</text>')


def line(x, y, u, v, color=RULE, width=1, dash='none'):
    parts.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{color}" '
                 f'stroke-width="{width}" stroke-dasharray="{dash}"/>')


def dot(x, y, color, radius=7):
    parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{color}"/>')


def finish(name):
    path = ROOT.parents[1]/'assets'/(name+'.svg')
    content = '\n'.join(parts+['</svg>', ''])
    if '--write' in sys.argv:
        path.write_text(content)
    else:
        assert path.read_text() == content, path



def path(points, color, dash='none'):
    xy=' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
    parts.append(f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}"/>')


def distance():
    start(420)
    label(40,34,'P01    /    Concentration (mg/L)',size=22,weight=700)
    x=lambda t: 84+260*(t-.3)
    y=lambda c: 360-260*(c-1)
    for a in [1,1.25,1.5,1.75,2]:
        line(84,y(a),420,y(a))
        label(70,y(a)+6,a,GREY,16,'end')
    for t in [.3,.5,.7,.9,1.1,1.3,1.5]:
        label(x(t),386,t,GREY,16,'middle')
    label(249,409,'Time (h)',anchor='middle')
    f=lambda t: 100/30*(exp(-4*t/30)-exp(-t))/(1-4/30)
    path([(x(t/100),y(f(t/100))) for t in range(38,160)],INK)
    t,c,p,u,q,d=RESULTS['foot']
    assert abs(f(t)-p)<1e-8 and abs(f(u)-q)<1e-8
    line(x(t),y(c),x(t),y(p),CLAY,3,'7 4')
    line(x(t),y(c),x(u),y(q),SEA,4)
    for a,b,color in [(t,p,CLAY),(u,q,SEA),(t,c,INK)]:
        dot(x(a),y(b),color)
    for i,(title,detail,color) in enumerate([
        ('Sample',f'{c:.3f} mg/L at {t:.2f} h',INK),
        ('At the recorded time',f'Vertical residual  {c-p:.3f} mg/L',CLAY),
        ('Nearest point on the curve',f'{q:.3f} mg/L at {u:.3f} h',SEA)]):
        dot(465,100+85*i,color)
        label(484,106+85*i,title,color,19,weight=700)
        label(484,133+85*i,detail)
    label(484,332,f'Scaled distance  {d:.3f}',SEA)
    finish('nearest-point')


def guards():
    start(365)
    label(32,35,'Predicted platelet response',size=22,weight=700)
    x=lambda i: 72+82*i
    y=lambda v: 293-2.25*v
    for a in range(0,101,25):
        line(72,y(a),730,y(a),CLAY if a==25 else RULE)
        label(60,y(a)+5,a,GREY,16,'end')
    for i in range(9):
        label(x(i),319,168*i,GREY,16,'middle')
    label(400,349,'Time (h)',anchor='middle')
    for key,color,dash in [('measured',SEA,'none'),('prediction',INK,'8 5')]:
        ps=[(x(i),y(v)) for i,v in enumerate(RESULTS[key])]
        path(ps,color,dash)
        for a,b in ps:
            dot(a,b,color,4)
    line(x(3),56,x(3),292,GREY,1,'4 4')
    label(x(3)+10,88,'Visit at 504 h',GREY)
    label(439,34,'Measured',SEA,18,weight=700)
    line(390,28,430,28,SEA,3)
    label(637,34,'Prediction',INK,18,weight=700)
    line(588,28,628,28,INK,3,'8 5')
    finish('visit-guard')


def forecasts():
    start(325)
    label(32,36,'Response at 9 h',size=22,weight=700)
    label(730,36,'5th, 50th and 95th percentiles',GREY,17,'end')
    x=lambda v: 240+(v-2.2)*490
    for i in range(6):
        v=2.2+.2*i
        line(x(v),56,x(v),275)
        label(x(v),301,f'{v:.1f}',GREY,16,'middle')
    for i,(k,t) in enumerate([('forecast','Through 4 h'),('smooth','All measurements')]):
        label(30,91+i*118,t,weight=700)
        for j,(suffix,c) in enumerate([('',INK),('-edited',CLAY)]):
            y=87+i*118+j*40
            a,b,z=RESULTS[k+suffix]['Y']
            line(x(a),y,x(z),y,c,3)
            dot(x(b),y,c)
            label(30,y+43,'6 h value changed',CLAY) if j==0 else None
            label(x(b)+10,y-9,f'{b:.3f}',c,16)
    finish('forecast-cutoff')


def sensitivity():
    start(337)
    label(35,35,'Fraction of variance',size=22,weight=700)
    for i,(k,name,c) in enumerate([('sobol','Complex at 1.5 h',SEA),('sobol-peak','Maximum over 6 h',CLAY)]):
        left=120+i*342
        label(left,80,name,c,20,weight=700)
        for t in [0,.2,.4,.6]:
            x=left+400*t
            line(x,95,x,249)
            label(x,273,t,GREY,16,'middle')
        for j,((a,b),name) in enumerate(zip(RESULTS[k],['log KON','log KOFF','log V'])):
            y=120+j*53
            if i==0:
                label(105,y+6,name,anchor='end')
            line(left,y,left+b*400,y,c,3)
            dot(left+400*b,y,c,8)
            dot(left+400*b,y,'#fafbf8',5)
            dot(left+400*a,y,c,5)
    label(265,315,'First order',INK)
    dot(245,309,INK,5)
    label(471,315,'Total',INK)
    dot(450,309,INK,8)
    dot(450,309,'#fafbf8',5)
    finish('binding-sensitivity')


if __name__=='__main__':
    distance()
    guards()
    forecasts()
    sensitivity()
