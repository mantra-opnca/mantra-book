"""Extract Chapter 14 evidence from the same simulation, summaries and plot tables."""
import json
from math import isclose
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TIMES = [.5, 1, 2, 4, 8, 12]
PROBS = [.1, .5, .9]
LIMIT = 2.5
IDS = [f'P{i:02}' for i in range(1, 31)]


def quantile(values, p):
    ordered = sorted(values)
    i, f = divmod((len(values)-1)*p, 1)
    j = int(i)
    return ordered[j]*(1-f) + ordered[j+1]*f


def interval(values):
    return [quantile(values, p) for p in (.05, .5, .95)]


def rank(x, values):
    return sum((y < x) + .5*(y == x) for y in values)/len(values)


def crossings(values):
    return [a + (b-a)*(LIMIT-u)/(v-u)
            for a, b, u, v in zip(TIMES, TIMES[1:], values, values[1:])
            if (u > LIMIT) != (v > LIMIT)]


def duration(values):
    bounds = [TIMES[0]] if values[0] > LIMIT else []
    bounds.extend(crossings(values))
    if values[-1] > LIMIT:
        bounds.append(TIMES[-1])
    return sum(b-a for a, b in zip(bounds[::2], bounds[1::2], strict=True))


def observed():
    records = json.loads((HERE.parent/'oral/events.json').read_text())['records']
    data = {(r['subject'], r['time']): r['value'] for r in records if r['kind']=='observation'}
    assert len(data) == 180
    return [[data[i, t] for t in TIMES] for i in IDS]


def tables(command, summary, view):
    spec = json.loads(subprocess.check_output(
        ['mantra', 'plot', command, summary, '--view', view]))
    return {t['id']: {c['name']: c['values']['data'] for c in t['columns']
                      if c['values']['kind']=='number'} for t in spec['tables']}


def extract(sim, peaks, report):
    records = json.loads(sim.read_text())['records']
    data = {(r['replicate'], r['subject'], r['time']): r['simulated_observation']
            for r in records if r['record_state']=='observed'}
    assert len(records) == len(data) == 200*30*6
    studies = [[[data[r, i, t] for t in TIMES] for i in IDS] for r in range(200)]
    ridges = [[quantile([row[j] for row in study], p) for study in studies]
              for j in range(6) for p in PROBS]
    obs = observed()
    nca = json.loads(peaks.read_text())
    derived = json.loads(report.read_text())
    assert nca['replicates'] == derived['replicates'] == 200
    assert nca['absent_simulated_profiles'] == derived['simulated_absent'] == 0
    assert nca['sources']['fitted_estimates']==derived['sources']['fitted_estimates']
    endpoint, = derived['request']['derived']
    assert endpoint['interpolation']=='linear_trapezoid'
    assert endpoint['metrics'][1]==dict(id='above',kind='duration_above',threshold=LIMIT,boundary='strict')
    assert derived['subjects'] == len(nca['profiles']) == 30
    for result in [nca, derived]:
        assert result['request']['interval'] == .9 and result['request']['quantile_type']=='type7'
        assert result['sources']['simulation_seed']=='87'
    stats = tables('nca-check', peaks, 'statistics')
    ranks = tables('nca-check', peaks, 'percentiles')
    metrics = {}
    for j, (name, fn) in enumerate([('cmax', max), ('tmax', lambda v: TIMES[v.index(max(v))])]):
        metric = nca['metrics'][j]
        assert metric['metric']==name and metric['observed_estimable']==30
        assert metric['simulated_estimable_range']==[30,30]
        sample = list(map(fn, obs))
        draws = [list(map(fn, study)) for study in studies]
        medians = list(map(median, draws))
        summary, = metric['simulated']
        assert summary['defined_replicates']==200 and summary['replicate_values']==medians
        assert median(sample)==metric['observed'][0]['value']==stats[f'observed{j}']['x'][0]
        assert rank(median(sample), medians)==summary['observed_percentile']
        for key, expected in zip(['lower','median','upper'], interval(medians)):
            assert isclose(expected, summary[key]) and summary[key]==stats[f'interval{j}'][key][0]
        percentiles = []
        for i, profile in enumerate(metric['profiles']):
            assert profile['profile']==IDS[i]+'#1' and profile['defined_replicates']==200
            assert profile['observed']['value']==sample[i]
            value = rank(sample[i], [study[i] for study in draws])
            assert value==profile['percentile']
            percentiles.append(value)
        histogram = stats[f'hist{j}']
        metrics[name] = dict(medians=medians, ranks=percentiles, bins=histogram['xmin']+
                             histogram['xmax'][-1:], counts=histogram['count'],
                             rank_counts=ranks[f'hist{j}']['count'])
    for j, (name, fn) in enumerate([('peak', max), ('duration', duration)]):
        view = derived['views'][j]
        assert view['name']==name and view['kind']=='distribution'
        statuses = derived['metrics'][j]['statuses']
        assert statuses == {'observed': {'ok':30}, 'simulated': {'ok':6000}}
        group, = view['strata']
        assert group['values']==30 and group['without_value']==0
        table = tables('vpc', report, name)['statistics']
        sample = list(map(fn, obs))
        draws = [list(map(fn, study)) for study in studies]
        for i, (p, row) in enumerate(zip(PROBS, group['quantiles'], strict=True)):
            assert row['defined_replicates']==200 and row['p']==p
            values = [quantile(sample, p), *interval([quantile(s, p) for s in draws])]
            for key, value in zip(['observed','lower','median','upper'], values):
                assert isclose(row[key], value) and table[key][i]==row[key]
        metrics[name] = dict(statuses=statuses, quantiles=group['quantiles'])
    return dict(ridges=ridges, **metrics)


def verify(evidence, rows):
    assert len(rows)==18
    for row, values in zip(rows, evidence['ridges'], strict=True):
        assert len(values)==200
        assert all(abs(x-y)<.000001 for x,y in zip(interval(values), row[3:], strict=True))
    sample = observed()
    assert [round(t, 3) for t in crossings(sample[0])] == [.854, 3.358]
    assert [round(max(sample[i]), 3) for i in (0,7)]==[2.946,2.947]
    assert [round(duration(sample[i]), 3) for i in (0,7)]==[2.504,2.797]
    for name, fn in [('cmax', max), ('tmax', lambda v: TIMES[v.index(max(v))])]:
        d = evidence[name]
        assert len(d['medians'])==200 and len(d['ranks'])==30
        edges = d['bins']
        for i, n in enumerate(d['counts']):
            assert n==sum(edges[i]<=v<edges[i+1] or v==edges[-1]==edges[i+1] for v in d['medians'])
        assert sum(d['counts'])==200
        assert d['rank_counts']==[sum(min(int(p*10),9)==i for p in d['ranks']) for i in range(10)]
        assert rank(median(map(fn,sample)), d['medians'])==(.565 if name=='cmax' else .5)
    assert evidence['cmax']['ranks'][0]==.83 and evidence['tmax']['ranks'][0]==.545
    assert sum(p<.05 or p>.95 for p in evidence['cmax']['ranks'])==2
    assert evidence['tmax']['medians']==[2]*200 and evidence['tmax']['rank_counts'][5]==27
    for name, fn in [('peak', max), ('duration', duration)]:
        d = evidence[name]
        assert d['statuses']=={'observed': {'ok':30}, 'simulated': {'ok':6000}}
        for p, q in zip(PROBS, d['quantiles'], strict=True):
            assert q['defined_replicates']==200 and q['p']==p
            assert isclose(q['observed'], quantile(list(map(fn,sample)),p))
            assert q['lower']<=q['observed']<=q['upper']
        mid = d['quantiles'][1]
        reference = interval(evidence['cmax']['medians']) if name=='peak' else [1.757132,1.977479,2.188348]
        assert all(abs(mid[k]-x)<.000001 for k,x in zip(['lower','median','upper'],reference))


def check_profiles(sim, peaks, report, rows):
    result = json.dumps(extract(sim, peaks, report), separators=(',', ':'))
    data = json.loads(result, parse_float=lambda v: round(float(v), 9))
    verify(data, rows)
    path = HERE/'profile-evidence.json'
    if '--write' in sys.argv:
        path.write_text(json.dumps(data, indent=2)+'\n')
    assert data == json.loads(path.read_text()), 'Predictive evidence differs from MANTRA'
