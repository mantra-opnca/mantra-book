import json, math
from pathlib import Path

def plot():
    src=Path('examples/oral')
    vals=json.loads((src/'results.json').read_text())['values']
    obs=json.loads((src/'events.json').read_text())['records'][1:7]
    x=lambda t: 82+48*t
    y=lambda c: 342-88*c
    lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 414" width="700" height="414">',
           '<rect width="700" height="414" rx="6" fill="#f7f6f0"/>',
           '<g font-family="sans-serif" font-size="17" text-anchor="middle" fill="#102e39">']
    for c in range(4):
        lines.append(f'<path d="M82 {y(c)}H658" stroke="#c4cecd"/><text x="60" y="{y(c)+6}">{c}</text>')
    for t in range(0,13,2):
        lines.append(f'<text x="{x(t)}" y="366">{t}</text>')
    lines.extend(['<text x="370" y="398">Time after dose (h)</text>',
                  '<text transform="translate(25,193) rotate(-90)">Concentration (mg/L)</text>'])
    for label,eta,ink,dash,pos in [('Typical',0,'#20675f','8 5',342),('P01 fitted',vals['eta'],'#915514','none',511)]:
        k=vals['CL']*math.exp(eta)/vals['V']
        a=vals['KA']
        pts=[]
        for i in range(241):
            t=i/20
            c=100*a/vals['V']*(math.exp(-k*t)-math.exp(-a*t))/(a-k)
            pts.append(f'{x(t):.2f},{y(c):.2f}')
        path=' '.join(pts)
        lines.append(f'<path d="M{path} M{pos-78} 30h34" fill="none" stroke="{ink}" stroke-width="3" stroke-dasharray="{dash}"/><text x="{pos+6}" y="36">{label}</text>')
    for o in obs+[dict(time=0.5,value=312/88)]:
        lines.append(f'<circle cx="{x(o["time"])}" cy="{y(o["value"])}" r="5" stroke="white" fill="#102e39"/>')
    lines.append('<text x="180" y="36">P01 observed</text></g></svg>')
    return '\n'.join(lines)
