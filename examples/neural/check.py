"""Check the exchange example, optional GPU comparison and cited validation cells."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile


here = Path(__file__).resolve().parent
read = lambda p: json.loads(p.read_text())
predictions = read(here/'predictions.json')


def reference(dose):
    # Independent classical RK4, using the balances, not the model expressions.
    for full in [False, True]:
        def rate(a, b):
            flux = 10*(math.tanh(a/50)-math.tanh(b/50))
            loss = 5*math.tanh(a/50) if full else a/10
            return -loss-flux, flux

        a, b, step = dose, 0., 0.005
        ticks = 0
        for t in [0.5, 1, 2, 4, 8, 12, 24]:
            while ticks < round(t/step):
                p, q = rate(a, b)
                r, s = rate(a+step*p/2, b+step*q/2)
                u, v = rate(a+step*r/2, b+step*s/2)
                w, z = rate(a+step*u, b+step*v)
                a += step*(p+2*r+2*u+w)/6
                b += step*(q+2*s+2*v+z)/6
                ticks += 1
            yield 'full' if full else 'hybrid', t, a


def evidence(src):
    path = src/'validation'
    report = read(path/'accelerator_g3/reports/crossover.json')
    assert len(report['rows']) == 82 and all(r['same_bytes'] for r in report['rows'])
    assert sum(r['warm_ratio'] < 1 for r in report['rows']) == 28
    assert sum(r['cuda']['items'] - r['cuda']['solved'] for r in report['rows']) == 5
    assert sum(r['cuda']['items'] for r in report['rows']) == 12119701
    for draws, host, gpu, warm in [(64,4.83,4.66,1.22),(1024,30.11,8.85,3.69)]:
        r, = [r for r in report['rows'] if r['case']=='neural-w32' and
              r['workload']=='importance' and r['subjects']==32 and r['draws']==draws]
        assert r['items'] == 32*draws == r['cuda']['solved']
        assert (round(r['off']['seconds'],2),round(r['cuda']['seconds'],2),
                round(r['warm_ratio'],2)) == (host,gpu,warm)
    table = (path/'neural_inference/README.md').read_text()
    for row in ['0/4 | 23.3 | -11.2 | 0.14 | 89.6 | 0.164 | 0.0835 | 0.0422 | 257 | 705',
                '0/4 | 23.3 | -11.2 | 0.14 | 89.6 | 0.164 | 0.0835 | 0.0422 | 97 | 224',
                '0/6 | 84.8 | 85.7 | 0/6 | 1.74', '0/6 | 125.6 | 50.3 | 0/6 | 0.818',
                '0/6 | 129.3 | 40.7 | 0/6 | 0.294']:
        assert row in table, row


def run(work, cuda):
    def execute(*args, **env):
        subprocess.run(args, cwd=work, check=True, stdout=subprocess.DEVNULL, env={**os.environ, **env})

    execute(sys.executable, here/'models.py', work)
    value = ['--generic-ode-solver-value-only', 'vern7_jet']
    for name, expected in predictions.items():
        execute('mantra','simulate',name+'.json','pair.json',*value,'--output','pair-out.json')
        rows = read(work/'pair-out.json')
        assert len(rows)==len(expected)==14
        assert all(abs(row['prediction']-e)<2e-6 for row,e in zip(rows,expected))
    for gain, amount in [('0.1',45.055933),('1',37.984663)]:
        execute('mantra','model','add-network','hybrid.json','Learn',
                '--input','Central:mg:0:50','--input','Peripheral:mg:0:50',
                '--hidden','4:tanh','--network-output','Rate:mg/h:identity:0:10',
                '--seed','17','--init-output-gain',gain,'--output','wide.json')
        execute(sys.executable,here/'attach.py','wide.json','rates.json')
        for filename, calls in [('wide.json',0),('rates.json',2)]:
            info = json.loads(subprocess.check_output(['mantra','inspect-model',filename],cwd=work))
            network, = [m for m in info['networks'] if m['id']=='Learn']
            assert network['distinct_calls']==calls and network['free_parameters']==17
        execute('mantra','simulate','rates.json','pair.json',*value,'--output','adjusted.json')
        row, = [r for r in read(work/'adjusted.json') if r['subject']=='P002' and r['time']==4]
        assert abs(row['prediction']-amount)<2e-5
    execute('mantra','simulate','hybrid.json','study.json',*value,'--seed','472',
            '--threads','2','--output','sim.json')
    execute(sys.executable,here/'observed.py','study.json','sim.json','data.json')
    fit = ['mantra','fit','estimate.json','data.json']
    for joint in [False, True]:
        extra = ['--uncertainty-request',here/'joint.json'] if joint else []
        execute(*fit,'--optimizer','rtr','--ode-gradient','contracted_adjoint',*value,
                '--generic-ode-solver-first-order','vern7_jet',
                '--generic-ode-solver-second-order','vern7_jet',
                '--generic-ode-solver-higher-order','vern7_jet',
                '--max-iterations','100',*extra,'--output','fit.json')
        result = read(work/'fit.json')
        assert result['converged'] and result['gradient_realization']=='contracted_adjoint'
        assert abs(result['objective']-204.98483549)<1e-5
        u = result['uncertainty']
        assert u['qualification']['qualified'] == joint
        counts = u['qualification']['fit']
        assert counts['evaluated_subjects']==32 and counts['failed_subjects']==0
        stats = {p['descriptor']['parameter']:p['natural'] for p in u['parameter_summaries']}
        assert abs(stats['W']['estimate']-.998477)<1e-5 and abs(stats['K']['estimate']-.102754)<1e-5
        assert abs(stats['SD']['estimate']-.494569)<1e-5
        assert abs(stats['omega_variance[ETA]']['estimate']-.02867535)<1e-5
        assert abs(stats['K']['standard_deviation']-(.00391539 if joint else .00386884))<1e-7
        if joint:
            assert abs(stats['W']['standard_deviation']-.00937677)<1e-7
            assert abs(u['natural_matrix_summary']['correlation'][0][1]+.15373)<.0001
        else:
            assert stats['W']['standard_deviation'] is None
            assert u['conditional_on_network_weights']['held_weights']==1

    for device in (['off','cuda'] if cuda else ['off']):
        execute(*fit,'--optimizer','variational','--population-objective','gaussian-variational-bound',
                '--variational-request',here/'training.json','--device',device,*value,
                '--generic-ode-solver-first-order','vern7_jet','--ode-gradient','checkpointed_adjoint',
                '--output',device+'.json',MANTRA_OUTCOME=device+'-outcome.json')
        outcome = read(work/(device+'-outcome.json'))
        assert outcome['status']=='success'
        r = read(work/(device+'.json'))['payload']['result']
        assert r['gradient_route']=='checkpointed_adjoint' and r['total_subjects']==32
        assert not r['converged'] and r['stop']=='budget' and abs(r['coordinates'][1]-.72148128)<1e-6
        if device=='cuda':
            assert outcome['device']['items_on_device']>0
            assert (work/'off.json').read_bytes()==(work/'cuda.json').read_bytes()


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--arithmetic',action='store_true')
    parser.add_argument('--cuda',action='store_true')
    args=parser.parse_args()
    for i,dose in enumerate([5,100]):
        for name,t,a in reference(dose):
            j=[.5,1,2,4,8,12,24].index(t)
            assert abs(a-predictions[name][7*i+j])<2e-5,(name,t,a)
    if args.source:
        evidence(args.source)
    if not args.arithmetic:
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp),args.cuda)
    print('Exchange balances and dose profiles checked.' if args.arithmetic else
          'Exchange profiles, joint and conditional uncertainty and variational stage checked.')
