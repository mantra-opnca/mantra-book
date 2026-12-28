"""Sample the IV trial on two scales, or render the saved samples with the standard library."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
DATA = HERE/'profiles.json'
SVG = HERE.parents[1]/'assets/pbpk.svg'


def sample():
    protocol = json.loads((HERE/'demo_iv.protocol.json').read_text())
    seconds = [i/1200 for i in range(1,61)]
    hours = [i/20 for i in range(5,121)]
    for arm in protocol['arms']:
        cp = next(s for s in arm['sampling'] if s['observation']=='cp')
        cp['times'] = sorted(set(cp['times'] + seconds + hours))
    with TemporaryDirectory() as folder:
        source, result = Path(folder)/'dense.json', Path(folder)/'curves.json'
        source.write_text(json.dumps(protocol))
        subprocess.run([os.environ.get('MANTRA_BIN','mantra'),'pbpk','trial','adult_reduced.system.json',
                        'demo_iv.model.json',source,'--compound','demo_iv.compound.json',
                        '--output',result],cwd=HERE,check=True)
        report = json.loads(result.read_text())
    curves = {}
    for arm in ('bolus','infusion'):
        values = {s['time']:s['value'] for s in report['samples']
                  if s['observation']=='cp' and s['arm']==arm}
        peak, = [r['value'] for r in report['metrics'] if r['arm']==arm and r['metric']=='cmax']
        curves[arm] = [round(peak,5) if arm=='bolus' else 0] + [
            round(values[t],5) for t in seconds+hours]
    return curves


def draw(curves):
    a = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 390" role="img">',
         '<title>Venous plasma concentrations after 100 mg IV</title>',
         '<rect width="920" height="390" rx="14" fill="#f7f7f2"/>',
         '<g font-family="Arial,sans-serif" fill="#19383c" font-size="16">']
    def label(x,y,text,anchor='middle',attr=''):
        a.append(f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" {attr}>{text}</text>')
    def line(x,y,u,v,color='#c8d6d3',width=1,style=''):
        a.append(f'<path d="M{x:g},{y:g} L{u:g},{v:g}" stroke="{color}" stroke-width="{width}" {style}/>')
    label(24,33,'Venous plasma (mg/L)','start','font-weight="bold"')
    colors = {'bolus':'#006e70','infusion':'#a14922'}
    dash = 'stroke-dasharray="8 5"'
    for arm,x,name in [('bolus',531,'Bolus'),('infusion',665,'1 h infusion')]:
        line(x,27,x+38,27,colors[arm],3,dash if arm=='infusion' else '')
        label(x+48,33,name,'start')
    for early,left in [(True,62),(False,515)]:
        height, width = 216, 364
        top = 30 if early else 1.6
        n = 60 if early else 115
        X = lambda i: left + width*i/n
        Y = lambda y: 308-height*y/top
        label(left,71,'First 3 minutes' if early else '15 minutes to 6 hours','start','font-weight="bold"')
        for t in ([0,10,20,30] if early else [0,.4,.8,1.2,1.6]):
            label(left-11,Y(t)+5,f'{t:g}','end')
            line(left,Y(t),X(n),Y(t))
        for t in ([0,1,2,3] if early else [.25,1,2,3,4,5,6]):
            label(X(t*20 if early else t*20-5),332,f'{t:g}')
        label(X(n/2),365,'Minutes after dose' if early else 'Hours after dose')
        if not early:
            line(X(15),92,X(15),308,'#8a9b97',1.5,'stroke-dasharray="3 4"')
            label(X(15)+10,110,'End of infusion','start','font-size="14"')
        for arm,color in colors.items():
            values = curves[arm][:61] if early else curves[arm][61:]
            assert len(values)==n+1 and 0<=min(values)<=max(values)<=top
            points=' '.join(f'{X(i):.2f},{Y(y):.2f}' for i,y in enumerate(values))
            style = dash if arm=='infusion' else ''
            a.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3.3" {style}/>')
            if not early:
                a.append(f'<circle cx="{left}" cy="{Y(values[0]):.2f}" r="5" fill="{color}"/>')
    return '\n'.join(a+['</g></svg>',''])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sample',action='store_true',help='Recompute with MANTRA')
    parser.add_argument('--write',action='store_true',help='Update the illustration')
    args=parser.parse_args()
    if args.sample and args.write:
        DATA.write_text(json.dumps(sample(),indent=2)+'\n')
    elif args.sample:
        assert sample()==json.loads(DATA.read_text())
    svg=draw(json.loads(DATA.read_text()))
    if args.write:
        SVG.write_text(svg)
    else:
        assert SVG.read_text()==svg
