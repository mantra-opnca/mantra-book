"""Paired replication of MANTRA's occasion-level clearance validation example."""
from concurrent.futures import ThreadPoolExecutor
from math import asinh, exp, isclose, log, sinh, sqrt
from pathlib import Path
from statistics import NormalDist, mean
import argparse
import json
import os
import random
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ORIGINAL = 20260921
REPEATS = range(ORIGINAL + 1, ORIGINAL + 21)
ARMS = ('identity', 'declared_shash')
N = NormalDist()


def truth(design):
    if design == 'oral':
        return (4., .3, .4, .7)
    if design == 'control':
        # Match the median and log interquartile range.
        t = N.inv_cdf(.75)
        center = sinh(.5/.6)
        width = sinh((asinh(.3*t)+.5)/.6) - sinh((asinh(-.3*t)+.5)/.6)
        return (5*exp(center), width/(2*t), 0., 1.)
    assert design == 'fits'
    return (5., .3, .5, .6)


def events(seed, design='fits'):
    # Match validation/scripts/generate_kappa_transforms_truth_recovery.py.
    cl0, sd, eps, delta = truth(design)
    rng = random.Random(seed)
    records = []
    for i in range(1, 201):
        subject = f'kappa-transform-{i:03d}'
        volume = 50 * exp(rng.gauss(0, .2))
        effects = [rng.gauss(0, sd) for _ in range(4)]
        amount = 0.
        for j, z in enumerate(effects):
            cl = cl0 * exp(sinh((asinh(z) + eps)/delta))
            start = 24. * j
            records.append(dict(subject=subject, time=start, order=0, source_row=len(records),
                                kind='dose', administration='iv', amount=100.))
            amount += 100
            for offset in (.5, 1.5, 3., 6., 12., 20.):
                pred = amount * exp(-cl/volume*offset)/volume
                value = round(max(1e-6, pred + rng.gauss(0, .15)), 8)
                records.append(dict(subject=subject, time=start+offset, order=None, source_row=len(records),
                                    kind='observation', value=value))
            amount *= exp(-cl/volume*24)
    return dict(schema_version='mantra.events/v1alpha5',
                units=dict(time='h', amount='mg', concentration='mg/L'), records=records)


def fit(folder, seed, design='fits'):
    oral = design == 'oral'
    folder = folder / str(seed)
    folder.mkdir()
    (folder/'events.json').write_text(json.dumps(oral_events(seed) if oral else events(seed,design)))
    arms = (*ARMS, 'declared_tukey_g_h') if seed == ORIGINAL else ARMS
    for arm in arms:
        package = HERE/(arm+'.model.json')
        if oral:
            package = HERE.parent/('skew-plain.json' if arm=='identity' else 'skew.json')
        cmd = [os.environ.get('MANTRA_BIN','mantra'), 'fit', package, 'events.json',
               '--threads', '4', '--max-iterations', '150' if oral else '500', '--output', arm+'.json']
        with (folder/(arm+'.log')).open('w') as log_file:
            code = subprocess.run(cmd, cwd=folder, stdout=log_file, stderr=subprocess.STDOUT).returncode
        (folder/(arm+'.exit')).write_text(str(code))
        print(seed, arm, code, flush=True)


def read(path):
    return json.loads(path.read_text())


def extract(result):
    if 'population_evaluation' in result:
        pop = result['population_evaluation']
        assert pop['objective_name']=='LaplaceContinuous'
        assert pop['total_subjects']==pop['evaluated_subjects']==150 and not pop['failed_subjects']
        model = result['model']
        block, = [b for b in model['random_effects'] if 'ETA_CL' in b['effects']]
        i = block['effects'].index('ETA_CL')
        return dict(converged=result['converged'], diagnostics=result['boundary_diagnostics'],
                    parameters={p['id']:p['value'] for p in model['parameters']},
                    variance=block['covariance'][i][i], nll=result['objective'])
    evaluation = result['occasion_population_evaluation']
    assert result['objective_decomposition']['objective_name'] == 'LaplaceContinuous'
    assert evaluation['total_subjects'] == evaluation['evaluated_subjects'] == 200
    assert evaluation['failed_subjects'] == evaluation['non_converged_subjects'] == 0
    assert result['converged']
    model = result['model']
    p = {row['id']:row['value'] for row in model['parameters']}
    block, = [b for b in model['random_effects'] if b['effects'] == ['KAPPA_CL']]
    diagnostic, = result['diagnostics']['kappa_shrinkage']['kappa_shape']
    assert diagnostic['estimated_count'] == 800 and diagnostic['name'] == 'KAPPA_CL'
    shape = diagnostic['shash']
    notes = result['boundary_diagnostics']
    assert all('trust region found no step' in note for note in notes)
    return dict(parameters=p, variance=block['covariance'][0][0], nll=result['objective'],
                plateau=bool(notes), skew=shape['sample_skewness'],
                excess=shape['sample_excess_kurtosis'], score_p=shape['score_p_value'])


def collect(folder, seed):
    rows = {}
    for arm in ((*ARMS, 'declared_tukey_g_h') if seed == ORIGINAL else ARMS):
        path = folder/str(seed)/arm
        assert path.with_suffix('.exit').read_text() == '0', path
        rows[arm] = extract(read(path.with_suffix('.json')))
    return rows


def quantile(row, prob):
    p = row['parameters']
    z = sqrt(row['variance'])*N.inv_cdf(prob)
    if 'KAPPA_CL_EPSILON' in p:
        z = sinh((asinh(z) + p['KAPPA_CL_EPSILON'])/p['KAPPA_CL_DELTA'])
    elif 'ETA_CL_EPSILON' in p:
        z = sinh((asinh(z) + p['ETA_CL_EPSILON'])/p['ETA_CL_DELTA'])
    elif 'KAPPA_CL_G' in p:
        g, h = p['KAPPA_CL_G'], p['KAPPA_CL_H']
        z = ((exp(g*z)-1)/g if g else z)*exp(h*z*z/2)
    return p['CL']*exp(z)


def target(prob, design='fits'):
    cl, sd, eps, delta = truth(design)
    return cl*exp(sinh((asinh(sd*N.inv_cdf(prob)) + eps)/delta))


def percentile(value, design='fits'):
    cl, sd, eps, delta = truth(design)
    return N.cdf(sinh(delta*asinh(log(value/cl)) - eps)/sd)


def summary(rows, design):
    complete = [pair for pair in rows.values() if all(r.get('converged',True) for r in pair.values())]
    print(design)
    expected = {
        'fits': [(27.14,3.39,20),(19.76,2.66,20),(12.34,2.45,20),(15.05,5.41,17),(27.22,6.23,20)],
        'control': [(3.35,4.69,6),(2.97,3.80,8),(2.22,2.45,8),(3.41,3.02,12),(3.86,3.73,8)],
        'oral': [(12.79,3.38,16),(9.23,2.49,16),(4.01,3.40,10),(12.55,9.26,14),(18.27,11.94,14)]
    }
    comparisons = []
    for prob in (.025, .05, .5, .95, .975):
        ref = target(prob,design)
        errors = [[abs(100*(quantile(pair[arm],prob)/ref-1)) for pair in complete] for arm in ARMS]
        wins = sum(b<a for a,b in zip(*errors))
        comparisons.append((round(mean(errors[0]),2),round(mean(errors[1]),2),wins))
        print(f'{prob:.3f}  truth {ref:.3f}   mean abs % error {mean(errors[0]):.2f}  {mean(errors[1]):.2f}'
              f'   closer with shape {wins}/{len(complete)} complete pairs of {len(rows)}')
    assert comparisons == expected[design], comparisons


def oral_events(seed):
    # Validation study A, using the same sampling times, dose and record layout.
    data = read(HERE.parent/'skew.events.json')
    rng = random.Random(seed)
    for i in range(150):
        z = rng.gauss(0, .3)
        cl = 4*exp(sinh((asinh(z)+.4)/.7))
        v = 20*exp(rng.gauss(0, .2))
        ka = 1.2*exp(rng.gauss(0, sqrt(.06)))
        k = cl/v
        for record in data['records'][9*i+1:9*i+9]:
            t = record['time']
            pred = 100*ka/(v*(ka-k))*(exp(-k*t)-exp(-ka*t))
            noise = rng.gauss(0, 1)*sqrt(.03**2 + (.06*pred)**2)
            record['value'] = round(max(1e-6,pred+noise),8)
    return data


def verify(data, source):
    assert events(ORIGINAL) == read(HERE/'events.json')
    assert oral_events(20260918) == read(HERE.parent/'skew.events.json')
    if source:
        root = source/'validation/random_effect_transforms/kappa'
        for name in ('events.json', 'identity.model.json', 'declared_shash.model.json',
                     'declared_tukey_g_h.model.json'):
            assert read(HERE/name) == read(root/'fixtures'/name), name
        for arm, row in data['original'].items():
            report = read(root/'reports'/f'fit_occasion_{arm}.json')
            compare(row, extract(report))
    for design in ('fits', 'control', 'oral'):
        rows = data[design]
        assert set(rows) == {str(seed) for seed in REPEATS}
        assert all(set(pair) == set(ARMS) for pair in rows.values())
        for prob in (.025, .05, .5, .95, .975):
            assert isclose(percentile(target(prob,design),design),prob)
        summary(rows, design)
    assert [sum(pair[a]['converged'] for pair in data['oral'].values()) for a in ARMS] == [17,17]
    assert sum(all(r['converged'] for r in pair.values()) for pair in data['oral'].values()) == 16
    for design, count in [('fits',5), ('control',2)]:
        assert sum(pair['declared_shash']['plateau'] for pair in data[design].values()) == count
    expected_limits = {'identity':[3.51,4.41,14.35,46.75,58.62],
                       'declared_shash':[4.72,5.39,12.88,55.66,80.93],
                       'declared_tukey_g_h':[4.69,5.36,12.95,54.95,80.50]}
    assert data['original'].keys() == expected_limits.keys()
    for arm, row in data['original'].items():
        limits = [quantile(row,p) for p in (.025,.05,.5,.95,.975)]
        assert [round(x,2) for x in limits] == expected_limits[arm]
        print(arm, 'limits', *(round(x,3) for x in limits))
        for i in (1,0):
            print('outside (%)', round(100*percentile(limits[i]),3),
                  round(100*(1-percentile(limits[-i-1])),3))


def compare(expected, observed):
    if isinstance(expected, dict):
        assert expected.keys() == observed.keys()
        for k in expected:
            compare(expected[k], observed[k])
    elif isinstance(expected, float):
        assert isclose(expected,observed,rel_tol=2e-5,abs_tol=1e-7), (expected, observed)
    else:
        assert expected == observed, (expected, observed)


def replay(folder, repeat, workers):
    fit(folder, ORIGINAL)
    data = {'original':collect(folder, ORIGINAL)}
    if repeat:
        for design in ('fits','control','oral'):
            work = folder/design
            work.mkdir()
            with ThreadPoolExecutor(workers) as pool:
                list(pool.map(lambda seed:fit(work,seed,design),REPEATS))
            data[design] = {str(seed):collect(work,seed) for seed in REPEATS}
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--repeat',action='store_true',help='Also rerun all 60 paired simulations')
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--record',action='store_true')
    args = parser.parse_args()
    ledger = HERE/'estimates.json'
    data = read(ledger)
    if args.record and (args.offline or not args.source or not args.repeat):
        parser.error('Recording requires --source and --repeat')
    if not args.offline:
        with tempfile.TemporaryDirectory() as tmp:
            observed = replay(Path(tmp),args.repeat,args.workers)
        if args.record:
            data = observed
        compare({k:data[k] for k in observed},observed)
    verify(data,args.source)
    if args.record:
        ledger.write_text(json.dumps(data,indent=2)+'\n')
