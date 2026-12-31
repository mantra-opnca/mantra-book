"""Chapter 23. Check the arithmetic offline, then reproduce the contrast with MANTRA."""
from copy import deepcopy
import json
from math import exp, isclose, log, pi, sqrt
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from contrast import exchange, summaries

here = Path(__file__).resolve().parent


def read(name):
    return json.loads((here / name).read_text())


def close(x, y, tol=0.00005):
    assert isclose(x, y, abs_tol=tol), (x, y)


events = read('events.json')
pop = read('population.json')
request = read('request.json')
fit = read('fit.json')
collapsed, laws = summaries(events, pop)
swapped = exchange(events)
other, other_laws = summaries(swapped, pop)
assert other == collapsed and other_laws == laws
assert len([r for r in events['records'] if r['kind']=='observation']) == 24
means = [r for r in collapsed['records'] if r['kind']=='aggregate_observation']
assert len(means) == 6
for r, expected in zip(means, [9.91489, 21.488, 39.48226, 3.60015, 23.55274, 35.34964]):
    assert r['statistics']['n'] == 8
    close(r['value'], expected)
for subject, weight, response in [('S0A1I1',61.51347,10.11192), ('S0A1I4',78.46307,23.78455)]:
    rows = [r for r in events['records'] if r['subject']==subject]
    close(next(r['value'] for r in rows if r.get('covariate')=='WT'), weight)
    close(next(r['value'] for r in rows if r['kind']=='observation'), response)

# Integrate the logistic dose fraction over log ED50. The independent lognormal
# multiplier of Emax has known moments. Neither step uses MANTRA quadrature.
law = pop['arms'][1]['law']
m, v = law['mean'][0], law['covariance'][0][0]
q = .16 + .75**2 * v
h = .75 * (m-log(70))
p = 1/(1+exp(h))
close(10+30*p, 25.77476)
close(10+30*p+15*(.09*p+q*p*(1-p)*(1-2*p)), 26.44765)
for n in [1000, 2000]:
    dz = 16/n
    grid = [-8+(i+.5)*dz for i in range(n)]
    def moment(k):
        return 30**k * exp(.09*k*k/2) * sum(
            dz*exp(-z*z/2)/sqrt(2*pi)/(1+exp(h+sqrt(q)*z))**k for z in grid)
    close(10+moment(1), 26.46542)
    close(sqrt((25+moment(2)-moment(1)**2)/8), 2.79013)
print('Checked arm means, exchange, Taylor correction and independent integration.')
if '--source' in sys.argv:
    root = Path(sys.argv[sys.argv.index('--source')+1])/'validation/aggregate_integration'
    results = json.loads((root/'reports/study.json').read_text())
    for local, original in [('model','emax.model'), ('events','emax_mixed.events'),
                            ('population','emax_mixed.population-description'),
                            ('request','emax.aggregation-request')]:
        assert read(local+'.json') == json.loads((root/'fixtures'/(original+'.json')).read_text()), local
    protocol = json.loads((root/'protocol.json').read_text())
    setup = protocol['tiers']['heldout']['estimation']
    base, = [s for s in setup['scenarios'] if s['name']=='base']
    assert base['individual']==['S0']
    assert [(s['n'],s['doses']) for s in base['design']['studies']] == [
        (n,[0,20,160]) for n in [20,60,40,80,30,50]]
    assert len(set(setup['held'])) == 3 and set(setup['held']) <= set(fit['fit']['held'])
    assert set(setup['held_without_individuals']) == set(setup['held']) | {'SIGMA'}
    gates = protocol['gates']['estimation']
    assert gates['max_failed_or_unconverged_share'] == .10 and gates['coverage_range'][0] == .85
    for name, wt, dose, count in [('aggregate',1.367,.193,19), ('mixed',.557,.172,20)]:
        rows = [r for r in results['estimation'] if r['scenario']=='base'
                and r['method']=='gauss_hermite' and r['data']==name]
        assert len(rows)==24 and all(r['failure'] is None for r in rows)
        assert sum(not r['converged'] for r in rows) == 3
        covered = [r['parameters']['E0']['covered'] for r in rows]
        assert None not in covered and sum(covered)==count
        for key, expected in [('THETA_WT',wt),('ED50',dose)]:
            close(sqrt(sum(r['parameters'][key]['error']**2 for r in rows)/24),expected,.0005)
    print('Checked both reporting arrangements against the six-study validation results.')
if '--arithmetic' in sys.argv:
    sys.exit()

with TemporaryDirectory() as directory:
    def run(action, req=request, data=events, population=pop):
        args = ['mantra','aggregate',action,str(here/'model.json'),'events.json',
                '--population','population.json','--request','request.json']
        for name, doc in [('events',data), ('population',population), ('request',req)]:
            Path(directory,name+'.json').write_text(json.dumps(doc))
        if action != 'check':
            args += ['--output',action+'.json']
        output = subprocess.check_output(args, cwd=directory, text=True)
        if action == 'check':
            return json.loads(output)
        return json.loads(Path(directory,action+'.json').read_text())

    check = run('check')
    assert len(check['individuals']) == 24 and len(check['arms']) == 3
    assert all(a['particles']==27 and a['n']==8 for a in check['arms'])
    for method, order, mu, se in [
        ('plug_in',0,25.77476,1.76777), ('taylor_first',0,25.77476,2.69504),
        ('taylor_second',0,26.44765,2.74044), ('gauss_hermite',3,26.46541,2.78716),
        ('gauss_hermite',7,26.46542,2.79013)]:
        rule = dict(kind=method)
        if order:
            rule.update(order=order, node_budget=400)
        report = run('moments',dict(request,method=rule))
        assert report['conditional_on_shared_effects_at_zero']
        arm = next(a for a in report['arms'] if a['subject']=='S1A1')
        record, = arm['records']
        close(record['mean'], mu)
        close(record['standard_error_of_mean'], se)
    for data, value, slope in [(events,90.12637,.63047),(swapped,89.80151,.19708)]:
        result = run('evaluate',data=data)
        assert result['objective']=='AggregateMomentGaussianNestedQuadrature'
        close(result['value'], value)
        close(result['gradient'][result['coordinates'].index('THETA_WT')], slope)
    fine = deepcopy(fit)
    for key in ('individual_rule','shared_rule','method'):
        fine[key]['order'] = 5
    for req, data, population, estimate, se, gap in [
            (fit,collapsed,laws,-1.23504,2.25462,.00002349),
            (fit,events,pop,-.96131,1.65168,.00443323),
            (fine,events,pop,-.96970,1.65776,.00003944)]:
        result = run('fit',req,data,population)
        assert result['converged'], result['stop']
        free, = [r for r in result['coordinates'] if not r.get('held')]
        assert free['name']=='THETA_WT'
        close(free['estimate'], estimate, .0002)
        close(free['standard_error'], se, .0002)
        close(result['gradient_consistency'], gap, .00002)
        print(result['individuals'], result['arms'], free['estimate'], free['standard_error'])
