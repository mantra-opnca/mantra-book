"""Check the plotted summaries against MANTRA reports or repeat the small analyses."""
import argparse
import csv
import io
from math import exp
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
EX = HERE.parent


def read(path):
    return json.loads(path.read_text())


def report_rows(base):
    study = read(base/'model_composition/reports/sequential_recovery.json')
    case = 'effect-compartment Emax'
    key = 'omega[pd.ETA_EC50]'
    assert study['truth'][case][key] == .08
    assert study['design']['replicates'] == 100 and study['design']['subjects'] == 40
    methods = ['simultaneous', 'ppp_and_d', 'ppp']
    rows = []
    for row in study['rows']:
        if row['case'] != case:
            continue
        fits = {f['mode']: f for f in row['fits']}
        assert all(fits[m]['converged'] for m in methods)
        rows.append([row['replicate'], *[fits[m]['parameters'][key]['estimate'] for m in methods]])
    assert sorted(r[0] for r in rows) == list(range(100))
    yield 'potency', ['replicate', *methods], sorted(rows)

    study = read(base/'tte_processes/reports/processes.json')
    arm = study['arms']['assessed']
    assert study['truth']=={'G':.1, 'H0':.08, 'OMEGA':.6}
    assert study['agq_nodes']==15 and arm['subjects']==300
    assert arm['wrong_implementation']=='event_at_the_upper_visit'
    assert arm['fits']['planned']==arm['fits']['converged']==60
    rows = []
    for r in arm['fits']['rows']:
        assert r['converged']
        rows.append([r['replicate'], *[r[fit][p] for p in ('H0','G')
                     for fit in ('estimate','reference','wrong')]])
    assert sorted(r[0] for r in rows) == list(range(60))
    yield 'visits', ['replicate', 'H0', 'H0_reference', 'H0_upper',
                     'G', 'G_reference', 'G_upper'], sorted(rows)


    case = base.parent/'examples/models/irt-adas-cog-reduced'
    fit = read(case/'expected/fit-lbfgs.json')
    assert fit['converged'] and fit['uncertainty']['qualified']
    p = fit['estimates']['parameters']
    for item,prob in [('ORI',.689),('NAM',.228)]:
        assert round(1/(1+exp(p['A_'+item]*p['B_'+item])),3)==prob
    # Cause-specific cumulative incidence under the book example at zero random effect.
    causes = read(EX/'events/causes.model.json')['scientific_model']
    params = {x['id']:x['value'] for x in causes['parameters']}
    h0,g = params['H0'],params['G']
    dt = .001
    hours = [(i+.5)*dt for i in range(10000)]
    incidences = [sum(h(t)*exp(-h0*(t+g*t*t/2))*dt for t in hours)
                  for h in (lambda t:h0, lambda t:h0*g*t)]
    assert round(incidences[1],3)==.201 and abs(sum(incidences)+exp(-1.2)-1)<1e-8
    keys = ['A_ORI','B_ORI','A_NAM','B_NAM','A_LNG','C1_LNG','D2_LNG','D3_LNG']
    yield 'items', keys, [[p[k] for k in keys]]
    total = read(case/'expected/vpc-total.json')
    assert total['subjects']==30 and total['replicates']==200 and total['simulated_absent']==0
    assert total['resolved_metrics'][1]['condition']==dict(comparison='greater_than_or_equal',
                                                          series='change',threshold=3.)
    worse = total['views'][-1]['strata'][0]
    assert (worse['held'],worse['not_held'],worse['undecided'])==(16,14,0)
    assert [round(worse['proportion'][k]*30) for k in ['lower','median','upper']]==[13,17,21]
    rows = []
    for name in ('nam','lng','total'):
        if name=='total':
            summary = total['views'][0]['summary']
        else:
            summary = read(case/f'expected/vpc-{name}.json')
        assert summary['replicates']==200 and all(b['simulated_absent']==0 for b in summary['strata'][0]['bins'])
        bins = summary['strata'][0]['bins']
        assert [b['lower'] for b in bins]==[0,1,2,3]
        for b in bins:
            if name=='total':
                point, = [p for p in b['simulated'] if p['probability']==.5]
                observed, = [p['value'] for p in b['observed'] if p['probability']==.5]
            else:
                key = '>= 1' if name=='nam' else '>= 3'
                point, = [p for p in b['proportions'] if p['category']==key]
                observed = point['observed']
            assert point['defined_replicates']==200
            rows.append([name,b['lower'],observed,point['lower'],point['median'],point['upper']])
    yield 'item-checks',['item','year','observed','lower','median','upper'],rows


def run_rows(work):
    def run(*args):
        subprocess.run(['mantra',*args],cwd=work,check=True,stdout=subprocess.DEVNULL)

    folder = EX/'applications/states'
    run('decode',folder/'model.json',folder/'events.json','--output','decoded.json')
    endpoint, = read(work/'decoded.json')['endpoints']
    subject, = endpoint['subjects']
    assert endpoint['states']==['calm','cluster'] and endpoint['summary']['scored_records']==24
    rows = [[r['time'], r['observation'], r['filtered'][1], r['smoothed'][1]]
            for r in subject['records']]
    assert [r[0] for r in rows]==[i for i in range(1,27) if i not in (7,8)]
    yield 'states', ['week','count','filtered','smoothed'], rows

    subprocess.run([sys.executable,EX/'events/prepare.py'],cwd=work,check=True)
    rows = []
    for clock in ('total','gap'):
        pair = [EX/'events'/f'recurrent_{clock}.model.json','recurrent.events.json']
        run('simulate',*pair,'--seed','71','--replicates','200','--output',clock+'.json')
        assert not read(work/(clock+'.json')).get('failures')
        run('vpc',*pair,'--simulation',clock+'.json','--request','request.json',
            '--output',clock+'.vpc.json')
        report = read(work/(clock+'.vpc.json'))
        assert report['unscored_subjects']==0 and report['replicates']==200
        assert report['quantity']=='mean_cumulative_count' and report['request']['interval']==.9
        curve, = report['strata'][0]['curves']
        for p in curve['points']:
            assert p['defined_replicates']==200 and p['at_risk']==4
            rows.append([clock, *[p[k] for k in ('time','observed','lower','median','upper')]])
    yield 'clocks', ['clock','hour','observed','lower','median','upper'], rows


def check(groups,record):
    for name,fields,rows in groups:
        buf = io.StringIO()
        writer = csv.writer(buf,lineterminator='\n')
        writer.writerow(fields)
        for row in rows:
            writer.writerow([format(v,'.9g') if isinstance(v,float) else v for v in row])
        path = HERE/(name+'.csv')
        if record:
            path.write_text(buf.getvalue())
        assert path.read_text()==buf.getvalue(),f'Review the study results in {path}'
        print(f'Checked {len(rows)} rows in {path.name}')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,help='MANTRA checkout with the full validation reports')
    parser.add_argument('--run',action='store_true',help='Repeat decoding and predictive checks')
    parser.add_argument('--record',action='store_true',help='Update the plotted data after review')
    args = parser.parse_args()
    if not (args.source or args.run):
        parser.error('Supply --source or --run')
    if args.source:
        check(report_rows(args.source/'validation'),args.record)
    if args.run:
        with tempfile.TemporaryDirectory() as tmp:
            check(run_rows(Path(tmp)),args.record)
