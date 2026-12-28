"""Reconcile the worked designs and decisions with MANTRA and closed-form AUC."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
from statistics import mean
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads((HERE / path).read_text())


def study(source):
    report = read(source.resolve() / 'validation/censored_design/reports/censored_design.json')
    assert report['settings'] == dict(draws=256, starts=4, replicates=200)
    result = {}
    for cell in report['cells']:
        if cell['target_fraction'] != .3:
            continue
        group = result[cell['schedule']] = {'limit': cell['lloq']}
        for name, row in cell['designs'].items():
            cl = row['parameters']['log_CL']
            group[name] = dict(hours=row['times'], fraction=row['expected_below_limit'],
                               counts=row['denominators'], coverage=cl['coverage_given_covariance'],
                               all_requested=cl['coverage_all_requested'])
    return result


def check_ads(source):
    root = source.resolve() / 'validation/pediatric_ads'
    req = read(root/'fixtures/full/reference.request.json')
    decision = req['decisions'][0]
    assert decision['domain']['values']==list(range(5,201,5))
    assert decision['bands']['cutpoints']==[6,8,12,20,40]
    assert req['strategy']==dict(kind='enumerate',separable=True)
    loss = req['criteria'][0]['statistic']
    assert (loss['kind'],loss['error'],loss['reduction'])==('target_loss','log_ratio','rmse')
    assert loss['metric']['trajectory']['window']==dict(start=0,end=24)
    full = read(root/'reports/full/workflow_full.json')
    trials = full['trials']
    ref = full['reference_doses']
    assert ref==[30,35,45,65,105,180]
    assert full['population']==30000 and full['trial_children']==16
    assert len(trials)==len({t['trial'] for t in trials})==500
    converged = [t for t in trials if t['converged']]
    assert len(converged)==484 and all(len(t['doses'])==6 for t in converged)
    assert Counter(t['doses'][0] for t in converged)=={25:249,30:227,35:8}
    grid = decision['domain']['values']
    assert [a for a in grid if .9<=a/ref[-1]<=1.1]==list(range(165,196,5))
    for lo,hi,first,joint in [(.6,1.4,484,484),(.9,1.1,227,51)]:
        accuracy = [[lo<=a/b<=hi for a,b in zip(t['doses'],ref)] if t['converged']
                    else [False]*6 for t in trials]
        assert sum(row[0] for row in accuracy)==first
        assert sum(map(all,accuracy))==joint
        if lo==.6:
            assert joint/len(trials)==full['study_power']


def run(folder, name, *args):
    out = folder / (name+'.json')
    subprocess.run([os.environ.get('MANTRA_BIN', 'mantra'), *args, '--output', out],
                   cwd=HERE, check=True)
    return read(out)


def calculate(folder):
    d = run(folder, 'sampling', 'design-sampling', 'model.json', 'events.json',
            'limits.json', '--threads', '1')
    assert d['search']['branches'][0]['starts'][0]['reason'] == 'MaxIterations'
    assert d['reporting_limits']['designs'][0]['design'] == 'baseline'
    assert [r['expected_fraction'] for r in d['reporting_limits']['designs'][0]['below_limit'][:3]] == [0, 4/64, 52/64]
    assert abs(d['baseline']['value']-28.23965) < .0001
    assert abs(dict(d['operator_comparisons'][0]['at'])['baseline']-29.97769) < .0001
    assert abs(d['fresh_draws']['fresh_draws_value']-29.18326) < .001
    assert abs(d['fresh_draws']['baseline_fresh_draws_value']-28.92278) < .001
    assert abs(d['selected']['value']-29.05236) < .001
    shift = d['reporting_limits']['score_shifts'][0]
    assert shift['design']=='baseline' and not shift['material']
    assert abs(shift['largest']['standard_errors']+1.4568)<.001
    assert abs(shift['largest']['monte_carlo_error']-.79057)<.001
    slope = next(s for s in d['time_derivative_check']
                 if s['at']=='baseline' and s['coordinate']=='g:s3')
    for (step,value),(fraction,expected) in zip(slope['central_differences'],
                                                [(.01,.13598),(.001,.06541)]):
        assert step==fraction and abs(value-expected)<.0001
    request = read('limits.json')
    op = request['information']['operator']
    op['kind'] = 'laplace_expected'
    del op['nodes_per_dimension']
    bad = folder/'ignore.json'
    bad.write_text(json.dumps(request))
    rejected = subprocess.run([os.environ.get('MANTRA_BIN', 'mantra'), 'design-sampling',
                               'model.json', 'events.json', bad], cwd=HERE, capture_output=True, text=True)
    assert rejected.returncode and 'limit' in rejected.stderr.lower(), rejected.stderr
    inputs = ['design', 'decision_oral.model.json', 'decision_oral.events.json']
    b = run(folder, 'rule', *inputs, 'bands.json')
    assert b['candidates'][0]['bindings'][0]['records_rewritten'] == 24
    p = run(folder, 'front', *inputs, 'pareto.json')
    assert p['selection']['status'] == 'pareto_front'
    pairs = []
    for c in p['candidates']:
        assert c['feasible'] and [v['id'] for v in c['criteria']] == ['light','heavy']
        assert all(v['denominators']['summarised'] == 6 for v in c['criteria'])
        pairs.append([c['assignment']['dose'][0], *[v['value'] for v in c['criteria']]])
    results = dict(bands={k:b['band_dp'][k] for k in
                          ('cutpoints','band_sizes','values','additive_total','reduced_loss')},
                   pairs=pairs, front=p['selection']['front'])
    for name in ('discrete','continuous','squared'):
        r = run(folder, name, 'design', 'target.model.json', 'target.events.json', name+'.json',
                '--parameter-uncertainty-report', 'draws.json')
        worlds = r['reoptimization']['worlds']
        assert all(w['status']=='selected' and w['weight']==.05 and w['main_selection_feasible']
                   and w['world']==f'draw_{i}' for i,w in enumerate(worlds))
        rows = r['candidates']
        results[name] = dict(costs=[[c['assignment']['dose'][0], c['cost']] for c in rows],
                             common=rows[r['selection']['selected']]['assignment']['dose'][0],
                             optima=[w['selected']['dose'][0] for w in worlds],
                             regret=mean(w['regret'] for w in worlds))
    return results


def compare(a,b):
    if isinstance(b,dict):
        assert a.keys()==b.keys()
        for k in b:
            compare(a[k],b[k])
    elif isinstance(b,list):
        assert len(a)==len(b)
        for x,y in zip(a,b):
            compare(x,y)
    elif isinstance(b,float):
        assert math.isclose(a,b,rel_tol=2e-6,abs_tol=1e-7), (a,b)
    else:
        assert a==b, (a,b)


def verify(d):
    b = d['bands']
    assert b['cutpoints']==[16,28,42] and b['values']==[10,20,30,40]
    assert b['band_sizes']==[3,2,2,5]
    compare(math.sqrt(b['additive_total']/12),b['reduced_loss'])
    pairs = d['pairs']
    assert [a for a,x,y in pairs]==list(range(2,121,2))
    assert d['front']==[i for i,(_,x,y) in enumerate(pairs)
                        if not any(u<=x and v<=y and (u<x or v<y) for _,u,v in pairs)]==list(range(6,21))
    errors = {a:(x,y) for a,x,y in pairs}
    acceptable = {a for a,(x,y) in errors.items() if y<=.60}
    assert min(acceptable,key=lambda a:errors[a][0])==24
    eligible = {a for a,(x,y) in errors.items() if x<=errors[50][0] and y<=errors[50][1]}
    assert 42 in eligible and 24 not in eligible

    targets = []
    for draw in read('draws.json')['draws']:
        assert draw['status']=='ok'
        cl,v,ka = draw['natural_values'][:3]
        k = cl/v
        auc = ka/(v*(ka-k))*((1-math.exp(-24*k))/k-(1-math.exp(-24*ka))/ka)
        targets.append(40/auc)
    assert len(targets)==20
    compare(targets,d['continuous']['optima'])
    compare(math.exp(mean(map(math.log,targets))),d['continuous']['common'])
    for key in ('continuous','discrete','squared'):
        result = d[key]
        power = 1 if key=='discrete' else 2
        def loss(a,t):
            return abs(math.log(a/t))**power
        for amount,cost in result['costs']:
            compare(mean(loss(amount,t) for t in targets),cost)
        if key!='continuous':
            compare([min(range(5,121,5),key=lambda a:loss(a,t)) for t in targets],result['optima'])
            assert result['common']==min(result['costs'],key=lambda row:row[1])[0]==75
        compare(mean(loss(result['common'],t)-loss(a,t)
                     for a,t in zip(result['optima'],targets)),result['regret'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--source',type=Path)
    parser.add_argument('--record',action='store_true')
    args = parser.parse_args()
    if args.record and (args.offline or not args.source):
        parser.error('Recording needs MANTRA and --source')
    if not args.offline:
        with tempfile.TemporaryDirectory() as folder:
            results = calculate(Path(folder).resolve())
        verify(results)
        if args.record:
            for stem,values in [('decisions',results),('studies',study(args.source))]:
                (HERE/(stem+'.json')).write_text(json.dumps(values,indent=2)+'\n')
        compare(results,read('decisions.json'))
    verify(read('decisions.json'))
    studies = read('studies.json')
    assert studies['sparse']['limit']==read('limits.json')['design']['groups'][0]['samples'][0]['lloq']['value']
    for key,converged,covered in [('baseline',200,187),('ignoring',120,90),('selected',200,182)]:
        row = studies['sparse'][key]
        assert row['counts']['requested']==200
        assert row['counts']['converged']==row['counts']['covariance_succeeded']==converged
        compare(covered/converged,row['coverage'])
        compare(covered/200,row['all_requested'])
    assert studies['rich']['limit']==.221
    assert all(studies['rich'][k]['counts']['converged']==200 for k in ('ignoring','selected'))
    if args.source:
        check_ads(args.source)
        compare(study(args.source),read('studies.json'))
    print('Checked sampling designs, bands, Pareto front and decisions under uncertainty.')
