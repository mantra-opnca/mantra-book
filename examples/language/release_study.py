"""Check study selection, provenance, composition and expansion against the release."""
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = Path(os.environ['MANTRA_SOURCE'])
CLI = os.environ['MANTRA_BIN']


def read(path):
    return json.loads(path.read_text())


def call(*args, fail=False):
    p = subprocess.run([CLI,*args],cwd=work, text=True, capture_output=True)
    assert (p.returncode!=0)==fail,(args,p.stderr[-480:])
    return p.stderr+p.stdout if fail else p.stdout


def package(path):
    return json.loads(call('model','check',path))['package_hash']


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)/'language'
    work.mkdir()
    oral = Path(tmp)/'oral'
    oral.mkdir()
    shutil.copy(HERE.parent/'oral/events.json',oral)
    for f in ['study.mantra','subset.json']:
        shutil.copy(HERE/f,work)
    source=read(oral/'events.json')
    source['records']=[r for r in source['records'] if r['subject']<='P10']
    assert read(work/'subset.json')==source
    call('dsl','check','study.mantra')
    for name in ['subset','detached','informed']:
        call('dsl','build','study.mantra','--build',name,'--out-dir',name)
        command=read(work/name/'manifest.json')['fit_command']
        assert Path(command[3]).name=={'subset':'subset.json','detached':'EVENTS.json','informed':'events.json'}[name], command
    call('dsl','fit','study.mantra','subset.json','--build','detached','--dry-run')
    call('dsl','fit','study.mantra','--build','subset','--dry-run')
    fit=['dsl','fit','study.mantra','--build','fixed']
    call(*fit,'--dry-run')
    call(*fit,'--keep-source','--bundle','run','--output','fit.json')
    result=read(work/'fit.json')
    assert result['converged'] and math.isclose(result['objective'],-57.1585342,abs_tol=1e-5)
    manifest=read(work/'builds/fixed/manifest.json')
    assert manifest['settings']['set']=='estimate'
    assert {r['setting']:r['from'] for r in manifest['settings']['values']}=={'Threads':'common','Max iterations':'set'}
    revision=json.loads(call('project','init','trial','--name','Oral'))
    build=json.loads(call('project','add-build','--project','trial','builds/fixed'))
    attempt=json.loads(call('project','record-attempt','--project','trial','--bundle','run'))
    assert revision['project_id']==build['project_id'] and attempt['analysis_id']
    assert build['build']=='fixed' and attempt['scientific_status']=='success'
    call('dsl','restore','--bundle','run','-o','restored.mantra')
    assert (work/'restored.mantra').read_bytes()==(HERE/'study.mantra').read_bytes()
    call('dsl','export','--bundle','run','-o','portable.mantra')
    call('dsl','fit','portable.mantra','--output','again.json')
    assert read(work/'again.json')['objective']==result['objective']
    call(*fit,'--settings','short','--out-dir','brief','--output','short.json')
    assert not read(work/'short.json')['converged']
    assert read(work/'brief/manifest.json')['semantic_hash']==manifest['semantic_hash']
    call(*fit,'--settings','short','--max-iterations','2','--out-dir','override','--output','two.json')
    assert '2' in read(work/'override/manifest.json')['fit_command']
    call('dsl','build',HERE/'shrinkage.mantra','--build','shrunk','--out-dir','shrink')
    assert 'regularized_horseshoe' in (work/'shrink/prior.json').read_text()
    call('dsl','build',HERE/'exposure/auc.mantra','--out-dir','auc')
    call('dsl','build',HERE/'pkpd/composed.mantra','--out-dir','assembled')
    assert package('assembled/model.json')==package(SOURCE/'examples/models/pkpd-composition/model.json')
    pkpd=HERE.parent/'library/studies/pkpd-composition'
    shutil.copytree(pkpd,work/'study')
    child=work/'study/pk.mantra'
    child.write_text(child.read_text().replace('CL = 3 ','CL = 4 '))
    assert 'stale_child' in call('dsl','check','study/study.mantra',fail=True)
    modules=SOURCE/'validation/model_text/extensions'
    for path in (HERE/'modules').glob('*.mantra'):
        assert path.read_bytes()==(modules/path.name).read_bytes()
        call('dsl','expand',path,'-o','expanded.mantra','--report','report.json')
        call('dsl','build','expanded.mantra','--out-dir',path.stem)
        assert package(work/path.stem/'model.json')==package(SOURCE/'examples/models'/path.stem/'model.json')
        for f in ('expanded.mantra','report.json'):
            (work/f).unlink()
    assert 'api_version' in call('dsl','extensions','--source','mantra.transit')
    work=shutil.copytree(HERE/'lab',work/'lab')
    call('dsl','expand','model.mantra',fail=True)
    call('dsl','check','model.mantra',fail=True)
    lock=(work/'mantra.lock').read_bytes()
    call('dsl','lock','--trust-project')
    assert (work/'mantra.lock').read_bytes()==lock
    call('dsl','expand','model.mantra','--trust-project','-o','expanded.mantra','--report','report.json')
    call('dsl','build','expanded.mantra','--out-dir','expanded')
    assert package('expanded/model.json')==package(HERE.parent/'oral/model.json')
    with (work/'modules/lab.lua').open('a') as f:
        f.write('\n-- edit\n')
    assert 'lock' in call('dsl','expand','model.mantra','--trust-project',fail=True)
    work=SOURCE/'examples/models/frem-covariates'
    call('simulate','model.json','events.json',fail=True)
    for mode in ('joint','conditional'):
        out=Path(tmp)/(mode+'.json')
        call('simulate','model.json','events.json','--experiment',mode,'--output',out)
        assert len(read(out))==210

print('Verified study fits, restore, export, project records, child pins, extensions and FREM experiments.')
