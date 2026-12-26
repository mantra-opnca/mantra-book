"""Small, dependency-free SVG vocabulary shared by the analytical figures."""
from pathlib import Path
from math import cos, sin, pi, exp, log, sqrt, erf, hypot
from xml.sax.saxutils import escape
import csv
import json
import sys

HERE = Path(__file__).resolve().parent
EX = HERE.parent
ROOT = EX.parent
INK, SEA, CLAY, BLUE = '#123745', '#00675f', '#a04220', '#365596'
PAPER, FOAM, MIST, SAND = '#faf9f4', '#c7e6dd', '#dfe8f6', '#f8dfc6'
GOLD, GRID, MUTED = '#f5c34d', '#c8d6d4', '#42606a'
drawn = {}


def data(name):
    return json.loads((EX/name).read_text())


def series(lo, hi, n=160):
    return [lo+(hi-lo)*i/n for i in range(n+1)]


def scale(a,b,x,y):
    return lambda t: x+(y-x)*(t-a)/(b-a)


def label(t):
    return f'{t:g}'.replace('-', '−')


class Canvas:
    def __init__(self, height, title):
        self.code = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{height}" viewBox="0 0 720 {height}" role="img">',
            f'<title>{escape(title)}</title>',
            '<g font-family="Arial, Helvetica, sans-serif" stroke-linejoin="round" stroke-linecap="round">']
        self.box(0,0,720,height,PAPER,r=9)

    def box(self,x,y,w,h,fill='none',edge='none',width=1.6,r=0):
        self.code.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{fill}" stroke="{edge}" stroke-width="{width}"/>')

    def dot(self,x,y,r=6,fill=SEA,edge=PAPER,width=2):
        self.code.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{edge}" stroke-width="{width}"/>')

    def text(self,x,y,s,size=18,color=INK,anchor='middle',bold=False):
        weight = 700 if bold else 400
        self.code.append(f'<text x="{x:.2f}" y="{y:.2f}" font-weight="{weight}" fill="{color}" font-size="{size}" text-anchor="{anchor}">{escape(str(s))}</text>')

    def path(self,xy,color=INK,width=2,dash='',fill='none'):
        points=' '.join(f'{x:.2f},{y:.2f}' for x,y in xy)
        style=f' stroke-dasharray="{dash}"' if dash else ''
        self.code.append(f'<polyline points="{points}" stroke="{color}" stroke-width="{width}" fill="{fill}"{style}/>')

    def line(self,x,y,u,v,color=GRID,width=1.5,dash=''):
        self.path([(x,y),(u,v)],color,width,dash)

    def arrow(self,points,color=INK,width=2.5,dash=''):
        (x,y),(u,v)=points[-2:]
        d=hypot(u-x,v-y)
        dx,dy=(u-x)/d,(v-y)/d
        self.path(points[:-1]+[(u-5*dx,v-5*dy)],color,width,dash)
        self.path([(u,v),(u-11*dx+5*dy,v-11*dy-5*dx),
                   (u-11*dx-5*dy,v-11*dy+5*dx),(u,v)],color,1,fill=color)

    def heading(self,x,y,s,color=SEA):
        self.text(x,y,s,19,color,'start',True)

    def node(self,x,y,w,title,subtitle='',fill=FOAM):
        h=62 if subtitle else 44
        self.box(x-w/2,y-h/2,w,h,fill,r=7)
        color = PAPER if fill in (INK,SEA,BLUE,CLAY) else INK
        self.text(x,y-3 if subtitle else y+6,title,18,color,bold=True)
        if subtitle:
            self.text(x,y+19,subtitle,16,color)

    def save(self,name,chapter):
        assert name not in drawn
        path=ROOT/'assets'/f'{name}.svg'
        doc='\n'.join(self.code+['</g>','</svg>',''])
        if '--write' in sys.argv:
            path.write_text(doc)
        if not path.exists() or doc!=path.read_text():
            raise SystemExit(f'Stale {name}.svg. Inspect the inputs and regenerate the illustrations.')
        drawn[name]=chapter
