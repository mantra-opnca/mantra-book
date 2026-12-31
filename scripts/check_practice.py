"""Execute the printed worked examples in disposable copies of the book inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import re
import shlex
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from recipes import RECIPES

ROOT=Path(__file__).resolve().parents[1]


def run(start, block):
    cwd=start
    for line in block.replace('\\\n',' ').splitlines():
        command=shlex.split(line)
        if not command:
            continue
        if command[0]=='cd':
            cwd=cwd/command[1]
            continue
        assert command[0] in ('mantra','python3'), line
        if command[0]=='python3':
            command[0]=sys.executable
        subprocess.run(command,cwd=cwd,stdout=subprocess.DEVNULL,check=True)
    return cwd


def example(chapter, match):
    text=(ROOT/'chapters'/(chapter+'.qmd')).read_text()
    block,=[b for b in re.findall(r'~~~sh\n(.*?)~~~',text,re.S) if match in b]
    return run(work,block)


def read(name):
    return json.loads((directory/name).read_text())


def close(a,b):
    assert abs(a-b)<.000005,(a,b)


def inputs(work):
    for folder in ['assets','examples','chapters','scripts']:
        shutil.copytree(ROOT/folder,work/folder,ignore=shutil.ignore_patterns('__pycache__','run'))
    shutil.copy(ROOT/'contents.json',work)


if '--figures' in sys.argv:
    for name,record in RECIPES.items():
        print('Reproducing',name,flush=True)
        with TemporaryDirectory() as tmp:
            work=Path(tmp)
            subprocess.run([sys.executable,ROOT/'examples/redraw.py',name,work/'copy.svg'],check=True)
            if 'commands' in record:
                inputs(work)
                run(work,'\n'.join(record['commands']))
    sys.exit(0)


with TemporaryDirectory() as tmp:
    work=Path(tmp)
    inputs(work)
    directory=example('convergence','--output trace-fit.json')
    fit=read('trace-fit.json')
    assert fit['converged'] and fit['iterations'][5]['rejection_reason']=='poor-model-agreement'
    assert fit['iterations'][5]['step']==0
    close(fit['population_evaluation']['subjects'][0]['laplace_nll'],-8.456751)
    directory=example('identifiability','--output local.json')
    info=read('local.json')
    assert info['kind']=='individual_expected_fim_at_eta_zero'
    assert info['parameters']==['log_CL','log_V','log_KA']
    for got,want in zip(info['values'][0],[17191.681498,9587.611423,-330.992069],strict=True):
        close(got,want)
    directory=example('covariates','--output path.json')
    search=read('path.json')
    assert search['selected']=='clearance~WT:linear' and search['failed_fits']==0
    directory=example('bayesian-inference','--output partial-fit.json')
    assert read('partial-study.json')['coordinate_labels']==['log_CL']
    for draw in read('partial-study.json')['draw_parameters']:
        close(dict(draw)['V'],30)
    for name,cl,volume in [('partial-fit.json',4.999189,25.011207),('joint-fit.json',4.975092,25.013561)]:
        if name=='joint-fit.json':
            run(directory,'mantra fit ../oral/model.json ../oral/events.json --population-prior correlated.json --output joint-fit.json')
        result=read(name)
        assert result['converged']
        close(result['model']['parameters'][0]['value'],cl)
        close(result['model']['parameters'][1]['value'],volume)
    refused=subprocess.run(['mantra','fit','../oral/model.json','../oral/events.json','--optimizer','nuts',
        '--population-objective','bayesian-joint-continuous','--sampling-request','sampling.json',
        '--population-prior','clearance.json'],cwd=directory,text=True,capture_output=True)
    assert refused.returncode and all(x in refused.stderr for x in ['log_V','log_KA','log_SD','omega_log_cholesky_0_0'])
    run(work,'\n'.join(RECIPES['clearance-chains']['commands']))
    for key,stage in [('nuts','sample'),('gibbs','centered')]:
        spec=read(key+'-trace.json')
        assert spec['analysis']=='posterior_trace' and spec['y']['limits']==[4.2,5.8]
        assert 'NOT QUALIFIED' in (directory/(key+'.svg')).read_text()
        columns={c['name']:c['values'] for c in spec['tables'][0]['columns']}
        rows=read(stage+'.json')['payload']['result']
        index,=[i for i,c in enumerate(rows['natural']) if c['summary']['name']=='CL' and c['chart']=='log_positive']
        assert len(rows['draws'])==200 and not rows['qualification']['qualified']
        for draw,chain,number,value in zip(rows['draws'],columns['chain']['codes'],
                                           columns['draw']['data'],columns['value']['data'],strict=True):
            assert chain==draw['chain'] and number==draw['draw']+1
            assert abs(value-math.exp(draw['population'][index]))<1e-12
    run(directory,'mantra plot posterior-trace sample.json --coordinate V --layout panels --output volume.json')
    run(directory,'mantra plot render volume.json --format svg --output volume.svg')
    directory=example('nonparametric','--output mobile.json')
    assert not read('mobile.json')['failed_subjects'] and len(read('mobile.json')['subjects'])==30
    directory=example('high-dimensional','--output surface.json')
    bank=read('surface.json')
    assert bank['checks']['passed'] and bank['checks']['anchor_difference']==0
    assert bank['totals']['points']==129 and bank['totals']['subject_evaluations']==3096
    assert bank['totals']['failed_points']==bank['totals']['failed_rows']==0
    directory=example('joint-models','--output decoded.json')
    endpoint,=read('decoded.json')['endpoints']
    assert endpoint['states']==['calm','cluster'] and endpoint['summary']['scored_records']==24
    rows=endpoint['subjects'][0]['records']
    for key,want in zip(['predicted','filtered','smoothed'],[.331812,.170311,.087882]):
        close(rows[0][key][1],want)
    close(sum(r['smoothed'][1] for r in rows),6.124313)
    directory=example('systems-pharmacology','--output slow-run.json')
    for name,k in [('slow',.4),('fast',4)]:
        endpoint,=read(name+'-run.json')['experiments'][0]['endpoints']
        assert endpoint['endpoint']=='BOUND'
        for t,value in zip(endpoint['times'],endpoint['values'],strict=True):
            close(value,.5*(1-math.exp(-k*t)))
    directory=example('dose-selection','--output amounts.json')
    amounts=read('amounts.json')
    assert amounts['selection']['selected']==1 and amounts['candidates'][1]['assignment']['dose']==[60]
    for row,cost in zip(amounts['candidates'],[.447533,.042068,.245614,.468757],strict=True):
        assert row['bindings'][0]['records_rewritten']==30
        close(row['criteria'][0]['value'],cost)
    directory=example('causal-inference','--output risks.json')
    assert read('fit.json')['converged']
    grid,=read('risks.json')['grids']
    assert grid['table']['analysed_subjects']==60 and grid['table']['events']==28
    assert grid['table']['exposure_imputation']==dict(requested=469,succeeded=469,failed=0)
    close(grid['contrasts'][0]['risk_difference'],-.008761)
    close(grid['contrasts'][0]['mc_standard_error'],.000863)
    assert {r['level']:r['verdict'] for r in grid['positivity'] if r['level'] in (1,2)}=={1:'sparse',2:'extrapolation_dominated'}
    directory=example('bioequivalence','--output paired.json')
    fit=read('fit.json')
    assert fit['converged'] and fit['uncertainty']['qualification']['qualified']
    paired=read('paired.json')
    assert paired['denominators']['pairs_successful']==150000 and paired['denominators']['pairs_failed']==0
    assert paired['decision']['verdict']=='pass'
    close(paired['metrics'][0]['lower'],.835083)
    close(paired['metrics'][0]['upper'],.887974)
    print('Worked commands, refusals, plots and application results checked.')
