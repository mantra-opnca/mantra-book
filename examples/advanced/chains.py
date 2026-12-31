"""Plot a population coordinate from one ordinary MANTRA posterior stage result."""
import argparse
import json
from math import exp, isfinite
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'illustrations'))
from draw import Canvas, scale, SEA, BLUE, CLAY, MUTED


def series(report, coordinate, natural=False):
    result = report['payload']['result']
    # The oral example has scalar parameters followed by one variance.
    indices = [i for i,s in enumerate(result['natural'])
               if s['kind'] in ('fixed_positive','residual_scale')
               and s['summary']['name']==coordinate]
    if len(indices)!=1:
        raise ValueError("Choose a positive scalar parameter by id")
    index, = indices
    if natural and result['natural'][index]['chart']!='log_positive':
        raise ValueError('Exponentiation here requires a log-positive scalar')
    rows = {}
    for draw in result['draws']:
        chain, step = draw['chain'], draw['draw']
        value = draw['population'][index]
        if step in rows.setdefault(chain, {}) or not isfinite(value):
            raise ValueError('Duplicate draw or nonfinite coordinate')
        rows[chain][step] = exp(value) if natural else value
    if len(rows)!=len(result['chains']) or not rows:
        raise ValueError('Check the number of chains')
    lines = []
    for key, values in sorted(rows.items()):
        if sorted(values)!=list(range(len(values))) or len(values)<2:
            raise ValueError('Expected consecutive retained draws starting at zero')
        lines.append((key, [values[i] for i in range(len(values))]))
    if len({len(v) for _,v in lines})!=1 or sum(len(v) for _,v in lines)!=result['coordinates'][index]['draws']:
        raise ValueError('Incomplete draws')
    return lines


def plot(report, coord, natural, output):
    rows = series(report, coord, natural)
    name = coord if natural else f'chart({coord})'
    result = report['payload']['result']
    state = 'qualified' if result['qualification']['qualified'] else 'unqualified'
    title = f"{result['optimizer']}  ·  {name}  ·  {state}"
    h = 156
    c = Canvas(h*len(rows)+94, title)
    c.heading(24,31,title)
    values = [v for _,vs in rows for v in vs]
    lo,hi = min(values),max(values)
    if hi==lo:
        raise ValueError('Constant coordinate. Inspect the chain.')
    n = len(rows[0][1])
    x = scale(1,n,115,685)
    for j,(chain,vs) in enumerate(rows):
        base = 46+h*j
        y = scale(lo,hi,base+119,base+16)
        color = [SEA,BLUE,CLAY][j%3]
        c.text(16,base+12,f'Chain {chain+1}',16,color,'start',True)
        for v in (lo,(hi+lo)/2,hi):
            c.line(115,y(v),685,y(v))
            c.text(105,y(v)+5,f'{v:.5g}',15,MUTED,'end')
        c.path([(x(i),y(v)) for i,v in enumerate(vs,1)],color,1.7)
    for i in sorted({1,n,max(1,n//2)}):
        c.text(x(i),base+145,i,16)
    c.text(396,base+178,'Retained draw',17)
    output.write_text('\n'.join(c.code+['</g>','</svg>','']))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',type=Path)
    parser.add_argument('coordinate')
    parser.add_argument('output',type=Path)
    parser.add_argument('--exp',action='store_true',help='Exponentiate a log-positive scalar')
    args = parser.parse_args()
    plot(json.loads(args.stage.read_text()),args.coordinate,args.exp,args.output)
