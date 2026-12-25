"""Check the calculations in Chapters 21–27. Only Chapter 24 runs MANTRA here."""
import json
import statistics
import subprocess
import sys
from math import exp, isclose, log, pi, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
from design import design

oral = Path(__file__).resolve().parents[1] / 'oral'


def close(x, reported, tol=5e-5):
    assert isclose(x, reported, abs_tol=tol), (x, reported)


# 21. Response, survival, filtering and scoring
close((1 + 1/3)/2, 2/3)
close(1/(1+1), 0.5)
survival = exp(-0.02*10)
close(survival, 0.819, .0005)
close(.02*survival, .0164)
p = .2*.8 / (.2*.8+.8*.1)
close(p, 2/3)
close(.7*p+.1*(1-p), .5)
for scores, expected in [([0,1,2],.7), ([2,1,0],1.3)]:
    close(sum(x*w for x,w in zip(scores,[.5,.3,.2])), expected)

# 22. Eight-hour concentration marginal over log-normal clearance
obs = [r['value'] for r in json.loads((oral/'events.json').read_text())['records'] if r['time']==8]
assert len(obs)==30
close(statistics.mean(obs), .93589337)
close(statistics.stdev(obs), .28785784)


def concentration(z):
    k = 4*exp(.30*z)/30
    return (100/30)*(exp(-8*k)-exp(-8))/(1-k)


close(concentration(0), 1.322, .0005)
for n in (2000, 4000):
    dz = 16/n
    z = [-8+(i+.5)*dz for i in range(n)]
    pairs = [(dz*exp(-x*x/2)/sqrt(2*pi), concentration(x)) for x in z]
    mu = sum(w*c for w,c in pairs)
    var = sum(w*(c-mu)**2 for w,c in pairs)
    close(mu, 1.32019217)
    close(var, .12133022)
    close(sqrt((var+.08**2)/30), .0653)
    close(.08/sqrt(30), .0146)

# 23. Equilibrium observations and kinetics at one minute
for ligand, fraction in [(1,1/3),(4,2/3)]:
    close(ligand*(1-fraction)/fraction, 2)
for on, off, response in [(.1,.2,.165),(1,2,.491)]:
    close(.5*(1-exp(-(2*on+off))), response, .0005)

# 24. Relative D-efficiency
close(exp((25.684992-26.728758)/3), .706154)
close(.30/sqrt(30), .055, .0005)

# 25. Superposition for two doses and the population optimum
for clearance, single, split in [(3,29.97,26.08),(4,23.82,21.50),(5,19.56,18.16)]:
    k = clearance/30
    def area(t,dose):
        return dose/30/(1-k)*((1-exp(-k*t))/k-(1-exp(-t)))
    close(area(24,100), single, .005)
    close(area(24,50)+area(12,50), split, .005)
close(40*exp(.019471), 40.786, .0005)
close(log(41.154/40.619)**2, .43604-.43587, .00001)

# 26. Conditional hazards and a contrast from rounded study averages
close(1-(1-.1)*(1-.2), .28)
close(63.91-47.76, 16.15)

# 27. Paired ratios, fitted bioavailability and exact binomial limits
close(sqrt(.8*4/4), .894, .0005)
close((.8+4)/(1+4), .96)
close(exp(-.1478), .863, .0005)
lo, hi = 0., 1.
for _ in range(60):
    p = (lo+hi)/2
    if 3*p*p*(1-p)+p**3 < .025:
        lo = p
    else:
        hi = p
close(hi,.094,.0005)
close(.975**(1/3),.992,.0005)
print('Chapters 21–27 arithmetic passed.')
if '--arithmetic' in sys.argv:
    sys.exit()

with TemporaryDirectory() as folder:
    work = Path(folder)
    for name, doc in zip(['three.json', 'design.json'], design()):
        (work/name).write_text(json.dumps(doc,indent=2)+'\n')
    subprocess.run(['mantra','design-sampling',oral/'model.json','three.json','design.json',
                    '--threads','4','--output','times.json'], cwd=work,check=True)
    d = json.loads((work/'times.json').read_text())
    for i,t in enumerate([.857923,3.532246,11.789253],1):
        close(d['selected']['design']['groups'][0]['times']['t'+str(i)], t)
    close(d['baseline']['value'],25.684992)
    close(d['selected']['value'],26.728758)
    close(d['baseline_efficiency'],.706154)
    designs = d['simulation_estimation']['designs']
    assert len(designs)==2
    for arm, sds in zip(designs, [[.060966,.014192,.044836],[.060943,.012891,.024413]]):
        counts = arm['denominators']
        assert counts['requested']==counts['converged']==counts['covariance_succeeded']==len(arm['replicates'])==20
        for i,sd in enumerate(sds):
            close(statistics.stdev(r['estimates'][i] for r in arm['replicates']),sd)
print('Chapter 24 schedule and 40 simulation-estimation replicates checked.')
