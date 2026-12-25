"""Build the local project in Chapters 28–30. Pass an unused directory to keep the files."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
oral = here.parent/'oral'
data = json.loads((oral/'events.json').read_text())
dose = data['records'][0]
assert (dose['subject'],dose['kind'],dose['amount']) == ('P01','dose',100)
dose['amount'] *= 10
obs = [r for r in data['records'] if r['kind']=='observation']
assert len(obs)==180 and len({r['subject'] for r in obs})==30
assert sorted({r['time'] for r in obs})==[.5,1,2,4,8,12]
assert max(obs,key=lambda r:r['value'])['time']==2
assert json.loads((here/'offline.json').read_text())['transport']==dict(kind='command',argv=['false'])
if '--arithmetic' in sys.argv:
    sys.exit()


def build(work):
    def command(*args, fail=False):
        result = subprocess.run(['mantra',*args],cwd=work,stdout=subprocess.PIPE)
        assert (result.returncode != 0)==fail, (args,result.returncode)
        return json.loads(result.stdout) if result.stdout.strip() else None

    def project(cmd,*args):
        return command('project',cmd,'--project','trial',*args)

    def step(name, view='corrected', revision='base', threads=1, iterations=200, extra=()):
        project('new-step',name,'--view',view,'--revision',revision,'--command','fit',
                '--','--threads',str(threads),'--max-iterations',str(iterations),*extra)
        a = command('project','submit','--step','trial/steps/'+name,'--wait',fail=name=='refused')
        (work/(name+'.json')).write_text(json.dumps(a,indent=2))
        return a['attempt_id']

    def result(attempt):
        return project('artifact',attempt,'--kind','fit_estimates')

    (work/'received.json').write_text(json.dumps(data,indent=2))
    command('project','init','trial','--name','oral')
    project('add-model',oral/'model.json','--name','base')
    project('add-data','received.json','--name','received')
    bad = work/'unsupported'
    bad.mkdir()
    header = json.loads((work/'trial/project.json').read_text())
    header['layout_version'] = 999
    (bad/'project.json').write_text(json.dumps(header))
    found = command('project','find','.','--max-depth','1')['projects']
    assert sorted(p['opens'] for p in found)==[False,True]
    assert next(p for p in found if not p['opens'])['reason']
    original = step('original','received')
    project('add-data',oral/'events.json','--name','corrected',
            '--corrects','received','--reason','P01 received 100 mg')
    assert project('stale')['counts']['requires_recomputation']==1
    project('transform','base','--op',json.dumps(dict(kind='set_initial',parameter='CL',value=5)),
            '--name','alternate')
    fit = step('fit')
    assert project('stale')['counts']['recomputed']==1
    second = step('second',revision='alternate')
    short = step('short',iterations=1)
    failed = step('refused',extra=('--optimizer','nuts'))
    assert 'BayesianJointContinuous' in json.loads((work/'refused.json').read_text())['failure']
    assert project('compare',original,fit)['ranking']['verdict']=='incompatible'
    fair = project('compare',fit,second,short,failed,'--name','choices')
    assert fair['counts']==dict(candidates=4,compared=3,failed=1,indeterminate=0)
    assert fair['ranking']['verdict']=='commensurate'
    decision = project('decide','--comparison','choices','--select',fit,
                       '--criterion','Converged on the corrected data from the prespecified start',
                       '--rationale','The two starts agree to three decimal places','--name','selected')
    for key,cl in [(original,5.992),(fit,5.054),(second,5.054)]:
        r = result(key)
        estimate = next(p['value'] for p in r['model']['parameters'] if p['id']=='CL')
        assert r['converged'] and abs(estimate-cl)<.0005
    assert not result(short)['converged']
    assert decision['outcome']['attempt_id']==fit
    assert command('job','status','trial/jobs/'+short)['state']=='completed'
    assert command('job','status','trial/jobs/'+failed)['state']=='failed'
    status = command('job','status','trial/jobs/'+fit)
    assert status['progress']['last']['event']=='run_completed'
    checks = command('site','check',here/'offline.json',fail=True)['checks']
    assert checks[0]['outcome']=='failed' and all(c['outcome']=='skipped' for c in checks[1:])
    repeat = step('again',threads=4)
    first, other = result(fit), result(repeat)
    assert abs(first['objective']+197.329445)<1e-5
    for doc,n in [(first,1),(other,4)]:
        assert doc['uncertainty']['runtime_policy'].pop('num_threads')==n
    assert json.dumps(first,sort_keys=True)==json.dumps(other,sort_keys=True)
    print('Six attempts checked, including the refusal and the short fit.')

    kinds = command('project','starter-kinds')['kinds']
    assert any(k['kind']=='fit-diagnostics' for k in kinds)
    project('starter-plotset','--fit',fit,'--output','panels.json')
    project('validate-plotset','panels.json')
    project('add-plotset','panels.json','--name','panels')
    plots = project('render-plotset','panels')['plots']
    assert len(plots)==9 and all(p['outcome']=='written' for p in plots)
    panel = next(p for p in plots if p['plot']=='observations')
    figure = panel['figure_id']
    assert panel['sources'][0]['attempt_id']==fit
    assert project('render-plotset','panels','--plot','observations')['plots'][0]['outcome']=='unchanged'
    rebound = project('render-plotset','panels','--plot','observations','--bind','fit='+original)['plots'][0]
    assert rebound['figure_id']!=figure and rebound['sources'][0]['attempt_id']==original
    project('export-figure',figure,'--format','png','--output','panel.png')
    digest = next(e['digest']['hex'] for e in panel['exports'] if e['format']=='png')
    assert hashlib.sha256((work/'panel.png').read_bytes()).hexdigest()==digest
    assert project('verify-figure',figure,'--file','panel.png')['valid']
    assert project('verify','--rederive')['valid']
    project('export','--archive','archive')
    assert command('project','import','--archive','archive','--into','reopened')['valid']
    assert command('project','verify','--project','reopened','--rederive')['valid']
    assert command('project','verify-figure','--project','reopened',figure,'--file','panel.png')['valid']
    (work/'report.md').write_text(f"""# Single oral dose

Thirty simulated participants received 100 mg each. The corrected data include
180 concentrations. The two converged LaplaceContinuous fits from different
starts gave population clearance estimates of 5.054 L/h. One additional fit
stopped after one iteration. A request for posterior sampling as a marginal fit
failed. The original data cut was excluded from the ranking.

![Observed concentrations at six times from 0.5 to 12 hours. The highest observation occurs at 2 hours.](panel.png)

Open circles represent individual observations in mg/L. There is no fitted
line. These observations alone give no assessment of predictive coverage.

- Decision {decision['decision_id']}
- Attempt {fit}
- Figure {figure}
- PNG digest {digest}
""")
    selection = command('project','show','--project','reopened','selected')['manifest']
    rows = command('project','runs','--project','reopened')['rows']
    assert len(rows)==6 and sum(row['execution_state']=='failed' for row in rows)==1
    row, = [r for r in rows if r['attempt_id']==selection['outcome']['attempt_id']]
    assert row['result']['converged'] and row['view_names']==['corrected']
    history = command('project','figures','--project','reopened','--all')['figures']
    assert len(history)==10 and sum(f['plot']=='observations' for f in history)==2
    assert command('project','show','--project','reopened',figure)['manifest']['sources'][0]['attempt_id']==fit
    if '--r' in sys.argv:
        subprocess.run(['Rscript',here/'reopen.R'],cwd=work,check=True)
    print('Plotset, comparison of sources and restored project checked.')


args = [x for x in sys.argv[1:] if x!='--r']
if args:
    directory = Path(args[0]).resolve()
    directory.mkdir()
    build(directory)
else:
    with TemporaryDirectory() as tmp:
        build(Path(tmp))
