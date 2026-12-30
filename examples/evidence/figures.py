"""Render three SVGs with the Python standard library. No plotting backend required."""
from collections import Counter
from html import escape
from math import erfc, exp, log10, pi, sqrt
import sys

from run import ROOT, read

RESULTS = read(ROOT/'results.json')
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


def effect():
    start(336)
    label(26, 36, 'Absolute error in the predicted effect', size=22, weight=700)
    x = lambda error: round(205+94*(4+log10(error)), 2)
    gate = x(0.03)
    parts.append(f'<rect x="205" y="76" width="{gate-205}" height="184" fill="#e0f2eb"/>')
    for power in range(-4, 2):
        u = x(10**power)
        line(u, 76, u, 260)
        label(u, 284, f'{10**power:g}', GREY, 16, 'middle')
    line(gate, 76, gate, 260, SEA, 2, '5 4')
    label(gate, 66, 'Tolerance  0.03', SEA, 17, 'middle', 700)
    for j, (name, dose) in enumerate([('low', 5), ('high', 400)]):
        for i, (hour, full, child) in enumerate(RESULTS['reduction'][name]):
            y = 101+96*j+40*i
            err = abs(child-full)
            col = SEA if err <= 0.03 else CLAY
            label(26, y+6, f'{dose} nmol', weight=700)
            label(134, y+6, f'{hour:g} h', GREY)
            line(205, y, 675, y)
            dot(x(err), y, col)
            label(776, y+6, f'{err:.5f}', col, 17, 'end', 700)
    label(440, 317, 'Absolute difference  (log scale)', anchor='middle')
    finish('reduction-errors')


def tail():
    # Integrate the conditional survival function against a standard normal density.
    # The reference report instead integrates marginal densities on a finite grid.
    start(390)
    label(26, 36, 'Probability that the three-record mean exceeds a threshold', size=22, weight=700)
    mu, sd = 2+0.6*0.64, sqrt(0.3**2/3+2*(0.6*0.64)**2)
    nodes = [(2+0.6*0.64*(i/100)**2, 0.01*exp(-0.5*(i/100)**2)/sqrt(2*pi))
             for i in range(-800,801)]
    def survival(t):
        return sum(w*0.5*erfc((t-m)/(0.3*sqrt(2/3))) for m,w in nodes)
    def gaussian(t):
        return 0.5*erfc((t-mu)/(sd*sqrt(2)))
    x = lambda t: 88+(t-2)*294
    y = lambda p: 88-77*log10(p)
    for n in range(4):
        v = y(10**(-n))
        label(74, v+5, f'{100*10**(-n):g}%', GREY, 16, 'end')
        line(88, v, 735, v)
    for t in [2,2.5,3,3.5,4]:
        label(x(t), 344, f'{t:g}', GREY, 17, 'middle')
    cut = mu+3*sd
    line(x(cut), 80, x(cut), 319, GREY, 1.5, '4 4')
    label(x(cut), 65, 'Mean + 3 SD', GREY, 17, 'middle')
    for fn, color, dash, name, key, position in [
            (survival, SEA, 'none', 'Nonlinear marginal', 'tail_beyond_3_sd', 88),
            (gaussian, CLAY, '8 4', 'Matched Gaussian', 'matched_gaussian_tail', 348)]:
        points = ' '.join(f'{x(i/100):.2f},{y(fn(i/100)):.2f}' for i in range(200,411))
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" '
                     f'stroke-width="3.5" stroke-dasharray="{dash}"/>')
        line(position, 60, position+38, 60, color, 3, dash)
        label(position+48, 66, name, color, 17, weight=700)
        p = fn(cut)
        assert abs(p/RESULTS['population']['square'][key]-1) < 0.01
        dot(x(cut), y(p), color)
        label(x(cut)+13, y(p)+5, f'{100*p:.3g}%', color, 17, weight=700)
    label(411, 375, 'Threshold (mg)', anchor='middle')
    finish('population-tail')


def packet():
    start(368)
    request = read(ROOT/'mmf/request.json')['context_of_use']['scope']['dose_amount']
    candidate, = [u for u in read(ROOT/'mmf/assessment.json')['candidate_uses']
                  if u['id']=='adult-75-mg']
    assert candidate['scope']['dose_amount'] == dict(lower=75, upper=75, unit='mg')
    doses = [r['amount'] for r in read(ROOT/'mmf/study.events.json')['records'] if r['kind']=='dose']
    assert set(doses) == {100} and len(doses) == 24
    assert (request['lower'],request['upper']) == (50,150)
    label(26, 36, 'Single oral dose in adults', size=22, weight=700)
    for i, name in enumerate(['Declared range', 'Proposed use', 'Study dose']):
        v = 80+i*42
        label(26,v+6,name)
        line(216,v,740,v)
    line(216,80,740,80,SEA,6)
    for i in range(5):
        u = 216+i*131
        line(u,75,u,181, RULE,1,'3 5')
        label(u,202,f'{50+25*i} mg', GREY,16,'middle')
    dot(347,122,CLAY)
    dot(478,164,INK)
    label(496,170,'24 participants',INK,17)
    line(26,226,774,226)
    label(26,260,'Assessment of 13 criteria',size=21,weight=700)
    counts = Counter(RESULTS['mmf']['outcomes'].values())
    for i,(code, name, color) in enumerate([('met','Met',SEA), ('not_met','Not met',CLAY),
                                          ('indeterminate','Indeterminate',INK), ('not_run','Not run',GREY)]):
        u = [26,270,413,638][i]
        for j in range(counts[code]):
            dot(u+8+j*23,296,color,8)
        label(u,337,f'{counts[code]}   {name}',color,18,weight=700)
    finish('mmf-scope')


if __name__ == '__main__':
    effect()
    tail()
    packet()
