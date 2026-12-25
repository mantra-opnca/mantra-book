"""Check identities in the six-attempt study and extend a separate import with a VPC."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

examples = Path(__file__).resolve().parents[1]
read = lambda path: json.loads(path.read_text())


def audit(work):
    def command(*args):
        raw = subprocess.check_output(['mantra','project',*args],cwd=work)
        if raw.strip():
            return json.loads(raw)

    def project(action,*args):
        return command(action,'--project','predictive',*args)

    if (work/'predictive').exists():
        raise SystemExit('The directory predictive already exists. Use a fresh exercise.')
    command('import','--archive','archive','--into','predictive')
    attempts = {key:read(work/(key+'.json')) for key in
                ['original','fit','second','short','refused','again']}
    fit = project('show','selected')['manifest']['outcome']['attempt_id']
    assert fit==attempts['fit']['attempt_id']
    rows = {row['attempt_id']:row for row in project('runs')['rows']}
    assert len(rows)==6 and set(rows)=={a['attempt_id'] for a in attempts.values()}
    assert len({r['fingerprint'] for r in rows.values()})==5
    assert attempts['again']['fingerprint']==attempts['fit']['fingerprint']
    assert attempts['again']['analysis_id']!=attempts['fit']['analysis_id']
    assert sum(r.get('result',{}).get('converged',False) for r in rows.values())==4
    assert 'result' not in rows[attempts['refused']['attempt_id']]
    assert attempts['short']['execution']['exit']['code']==0
    assert attempts['short']['scientific_status']=='partial'
    for name,cl,sd,var in [('original',5.99204,.32314,.51727),('fit',5.05418,.05693,.04164),
                           ('short',4.00059,.08464,.08995)]:
        result = project('artifact',attempts[name]['attempt_id'],'--kind','fit_estimates')
        params = {p['id']:p['value'] for p in result['model']['parameters']}
        assert abs(params['CL']-cl)<.00001 and abs(params['SD']-sd)<.00001
        assert abs(result['model']['random_effects'][0]['covariance'][0][0]-var)<.00001
        if name=='short':
            assert not result['converged'] and abs(result['objective']-2528.168662)<.00001
        if name=='fit':
            (work/'estimates.json').write_text(json.dumps(result,indent=2)+'\n')
    assert 'vpc' in {p['name'] for p in read(work/'panels.json')['omitted']}
    project('new-step','replicate','--view','corrected','--revision','base','--command','simulate',
            '--request','fit=estimates.json','--','--seed','87','--replicates','200')
    run = command('submit','--step','predictive/steps/replicate','--wait')
    assert run['scientific_status']=='success'
    sim = run['attempt_id']
    project('starter-plotset','--fit',fit,'--simulation',sim,'--vpc-request',
            examples/'inference/vpc.json','--output','extended.json')
    project('validate-plotset','extended.json')
    project('add-plotset','extended.json','--name','extended')
    plot, = project('render-plotset','extended','--plot','vpc')['plots']
    assert plot['outcome']=='written'
    assert {s['name']:s['attempt_id'] for s in plot['sources']}==dict(fit=fit,simulation=sim)
    project('export-figure',plot['figure_id'],'--format','svg','--output','vpc.svg')
    assert project('verify-figure',plot['figure_id'],'--file','vpc.svg')['valid']
    # Compare the rendered marks. A fresh import has new identifiers in the footer.
    def marks(svg):
        return [(el.tag,el.attrib) for el in ElementTree.parse(svg).iter()
                if el.tag.split('}')[-1] in ('path','circle','polyline','polygon','line','rect')]
    original = marks(examples.parent/'assets/project-vpc.svg')
    assert original and marks(work/'vpc.svg')==original
    print('Checked the six attempts and the new predictive figure.')


if __name__=='__main__':
    if len(sys.argv)==2:
        audit(Path(sys.argv[1]).resolve())
    else:
        with TemporaryDirectory() as tmp:
            work = Path(tmp)/'lesson'
            subprocess.run([sys.executable,examples/'workflow/check.py',work],check=True)
            audit(work)
