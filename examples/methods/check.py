"""Compare integrators, criteria and fitting methods on copies of the oral study."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ORAL = HERE.parent/'oral'
SOLVERS = 'bdf tsit45 esdirk34 rodas4 rodas4_jet tsit45_jet vern7_jet auto'.split()
RATES = [1, 10, 100, 1000]
LAWS = ['first-order-gaussian-continuous', 'first-order-conditional-gaussian-continuous',
        'prior-moment-gaussian-continuous']
CRITERIA = {'LaplaceContinuous': [],
            'AdaptiveGaussHermiteContinuous': ['--agq-nodes', '7'],
            'LaplaceExpectedCurvatureContinuous': ['--expected-curvature']}


def run(*args, refusal=None):
    p = subprocess.run([os.getenv('MANTRA_BIN', 'mantra'), *args], text=True, capture_output=True)
    if refusal:
        assert p.returncode and refusal in p.stderr, (args, p.stderr)
        return
    if p.returncode:
        raise RuntimeError(f'{args}: {p.stderr}')
    return json.loads(p.stdout)


def concentration(t, rate):
    k = 4/30
    return 100/30*rate/(rate-k)*(math.exp(-k*t)-math.exp(-rate*t))


def integrate(d):
    model = run('lower-model', ORAL/'model.json')
    data = json.loads((ORAL/'events.json').read_text())
    data['records'] = [r for r in data['records'] if r['subject']=='P01']
    (d/'one.json').write_text(json.dumps(data))
    ka, = [p for p in model['scientific_model']['parameters'] if p['id']=='KA']
    samples = {}
    for rate in RATES:
        ka['value'] = rate
        (d/'ode.json').write_text(json.dumps(model))
        for solver in SOLVERS:
            args = ['simulate', d/'ode.json', d/'one.json', '--seed', '12', '--replicates', '1',
                    '--no-random-effects', '--no-residual-noise', '--generic-ode-backend',
                    'integrator', '--generic-ode-solver-value-only', solver, '--threads', '1',
                    '--solver-telemetry', d/'counts.json']
            records = run(*args)['records']
            assert [r['time'] for r in records] == [.5, 1, 2, 4, 8, 12]
            error = max(abs(r['prediction']-concentration(r['time'],rate)) for r in records)
            cost, = [r for r in json.loads((d/'counts.json').read_text())['by_order'] if r['order']=='value']
            assert cost['solves']==1 and not cost['failed_solves']
            samples.setdefault(solver,[]).append(dict(steps=cost['steps'], error=float(f'{error:.3g}')))
            if rate==1000 and solver in ('tsit45','auto'):
                limited = args+['--generic-ode-step-budget','500']
                if solver=='tsit45':
                    run(*limited, refusal='StepBudgetExceeded')
                else:
                    retry = run(*limited)['records']
                    assert len(retry)==6 and max(abs(r['prediction']-concentration(r['time'],rate))
                                                  for r in retry)<1e-5
    return samples


def compare(d):
    original = ORAL/'model.json'
    events = ORAL/'events.json'
    package = json.loads(original.read_text())
    model = package['scientific_model']
    model['parameters'].append(dict(id='PROP',role='residual',domain='positive',
                                    unit={'symbol':'1'},value=0.1))
    model['endpoints'][0]['likelihood'] = dict(kind='combined_normal',sigma_add='SD',sigma_prop='PROP')
    (d/'combined.json').write_text(json.dumps(package,indent=2)+'\n')
    evaluation = {}
    for name, path in [('additive',original), ('combined',d/'combined.json')]:
        expected = run('evaluate-population',path,events,'--expected-curvature')
        conditional = run('evaluate-population',path,events,'--population-objective',LAWS[1])['evaluation']
        assert expected['evaluated_subjects']==expected['total_subjects']==conditional['total_subjects']==30
        assert not expected['failed_subjects'] and conditional['counts']['observed']==180
        evaluation[name] = [round(expected['objective'],6),round(conditional['value'],6)]
    fit = ['fit',original,events,'--threads','1','--max-iterations','100','--optimizer']
    matrix = {}
    for name, options in CRITERIA.items():
        matrix[name] = {}
        for method in ('rtr','lbfgs','fisher','joint-simultaneous'):
            if method=='joint-simultaneous' and options:
                run(*fit,method,*options,refusal='does not support '+name)
                matrix[name][method] = 'refused'
                continue
            result = run(*fit,method,*options)
            pop = result['population_evaluation']
            assert pop['objective_name']==name
            assert pop['total_subjects']==pop['evaluated_subjects']==30 and not pop['failed_subjects']
            if name=='AdaptiveGaussHermiteContinuous':
                assert pop['marginal_approximation']['nodes_per_dimension']==7
            last = result['iterations'][-1]
            matrix[name][method] = dict(nll=round(result['objective'],6),converged=result['converged'],
                qualified=result['uncertainty']['qualification']['qualified'],
                clearance=round(result['model']['parameters'][0]['value'],5),
                last_trials=last.get('evaluations',{}).get('trial'),zero_step=last.get('step')==0 if 'step' in last else None)
    gaussian = {}
    for law in LAWS:
        extra = ['--prior-moment-nodes','3'] if law==LAWS[2] else []
        r = run(*fit,'full-fisher-rao-trust-region','--population-objective',law,*extra)['header']
        assert r['converged'] and r['standing']['total_subjects']==30 and not r['standing']['failed_subjects']
        gaussian[r['objective_name']] = round(r['model']['parameters'][0]['value'],5)
    return dict(fixed=evaluation, fits=matrix, gaussian=gaussian)


def validate(data):
    assert data['rates']==RATES and set(data['solvers'])==set(SOLVERS)
    for rows in data['solvers'].values():
        assert len(rows)==len(RATES) and all(0<=r['error']<1e-5 and r['steps']>0 for r in rows)
    assert data['solvers']['tsit45']==data['solvers']['auto']
    assert data['fixed']['additive']==[2860.609635]*2
    assert data['fixed']['combined']==[524.239008,503.354967]
    assert set(data['fits'])==set(CRITERIA)
    for name, rows in data['fits'].items():
        assert rows['rtr']['converged'] and rows['rtr']['qualified']
        assert rows['fisher']['converged'] and not rows['fisher']['qualified']
        assert abs(rows['rtr']['nll']-rows['lbfgs']['nll'])<1e-5
        assert (rows['joint-simultaneous']=='refused') == (name!='LaplaceContinuous')
    last = data['fits']['LaplaceExpectedCurvatureContinuous']['lbfgs']
    assert not last['converged'] and last['zero_step'] and last['last_trials']==25


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--source',type=Path)
    parser.add_argument('--export',type=Path,help='New folder for generated study inputs')
    args = parser.parse_args()
    if args.source:
        study = (args.source/'validation/ode_solver_cost/README.md').read_text()
        assert '1.43 nats' in study and '99 | 100 (not converged)' in study
        assert 'mm_stiff` | `rtr` | 1.27 | 12 | 6.59 | 13' in study
    saved = HERE/'results.json'
    if not args.offline:
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            actual = dict(rates=RATES,solvers=integrate(folder),**compare(folder))
            validate(actual)
            if args.export:
                args.export.mkdir(parents=True)
                for name in ['one.json','ode.json','combined.json']:
                    (args.export/name).write_bytes((folder/name).read_bytes())
        if args.record:
            saved.write_text(json.dumps(actual,indent=2)+'\n')
        assert actual==json.loads(saved.read_text()), 'Review solver counts, fit outcomes and numerical precision.'
    validate(json.loads(saved.read_text()))
    print('Checked the oral solver, objective and optimizer comparisons.')
