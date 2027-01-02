"""Replay the model language lesson without modifying the example library."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from figure import HERE, draw
import bundled

ROOT = HERE.parents[1]
ORAL = HERE.parent/'oral'


def read(path):
    return json.loads(Path(path).read_text())


def run(*args, status=0):
    proc = subprocess.run([os.environ.get('MANTRA_BIN','mantra'), *args], cwd=work,
                          text=True, capture_output=True)
    assert proc.returncode==status, (args,proc.stdout,proc.stderr)
    return proc.stdout


def check(name, status=0):
    return json.loads(run('dsl','check',name,'--format','json',status=status))


def build(source, name):
    run('dsl','build',source,'--build',name,'--out-dir',name)
    manifest = read(work/name/'manifest.json')
    assert manifest['build']['name']==name
    for record in manifest['artifacts']:
        assert sha256((work/name/record['path']).read_bytes()).hexdigest()==record['sha256']
    return manifest


def verify_listings():
    text = (ROOT/'chapters/model-language.qmd').read_text()
    prefix,extra=text.split('### Exchanging requests {#sec-exchange-requests}')
    exercise,rest=extra.split('## A model assembled with Lua')
    choices=(HERE/'choices.mantra').read_text()
    for part in re.findall(r'^~~~text\n(.*?)^~~~$',exercise,re.M|re.S):
        assert part in choices,part
    original,study=rest.split('## Fitting a study document')
    bundled.verify()
    before_modules,examples=study.split('{#sec-language-modules}')
    study=before_modules+examples.split('### A local declaration')[1]
    samples=['study.mantra','pkpd/composed.mantra','lab/model.mantra']
    for file,part in zip(samples,re.findall(r'^~~~text\n(.*?)^~~~$',study,re.M|re.S),strict=True):
        doc=(HERE/file).read_text()
        if file=='pkpd/composed.mantra':
            doc=re.sub(r'^    Hash .*\n','',doc,flags=re.M)
        assert part in doc,file
    text=prefix+original
    blocks = re.findall(r'^~~~text\n(.*?)^~~~$',text,re.M|re.S)
    for file,parts in [('oral',blocks[:-1]),('volume',blocks[-1:])]:
        assert '\n'.join(parts)==(HERE/(file+'.mantra')).read_text(), file
    draw()


def replay():
    for name in ('oral.mantra','volume.mantra'):
        shutil.copy(HERE/name,work)
        run('dsl','fmt',name,'--check')
    shutil.copy(ORAL/'events.json',work)
    grammar = run('dsl','reference')
    assert sha256(grammar.encode()).hexdigest()==read(ROOT/'reference/guides.json')['model-text-reference.md']
    model = check('oral.mantra')
    assert model['status']=='compiles' and [d['code'] for d in model['diagnostics']]==['unverified_unit']
    assert [b['build'] for b in model['builds']]==['base','fixed','informed']
    run('dsl','builds','oral.mantra')
    text = (work/'oral.mantra').read_text()
    (work/'wrong.mantra').write_text(text.replace('Clearance = clearance','Clearance = clearanc'))
    error = check('wrong.mantra',1)['diagnostics'][0]
    assert error['code']=='undeclared_name' and error['suggestions'][0]['replacement']=='clearance'
    (work/'units.mantra').write_text(text.replace('Observe DV from oral\n','Observe DV from oral\n    Unit = mg/L\n'))
    units = check('units.mantra')
    assert not units['diagnostics'] and units['semantic_hash']!=model['semantic_hash']

    for name,expected in read(HERE/'results.json').items():
        manifest = build('oral.mantra',name)
        assert read(work/name/'model.json')==read(ORAL/'model.json')
        assert manifest['semantic_hash']==model['semantic_hash']
        command = manifest['fit_command']
        extra = {'base':[], 'fixed':['--held-request','fixed/held.json'],
                 'informed':['--population-prior','informed/prior.json']}[name]
        assert command==['mantra','fit',name+'/model.json','EVENTS.json',*extra]
        output = name+'-fit.json'
        run('fit',name+'/model.json','events.json',*extra,'--threads','1',
            '--max-iterations','100','--output',output)
        report = read(work/output)
        pop = report['population_evaluation']
        assert report['converged'] and pop['objective_name']=='LaplaceContinuous'
        assert pop['evaluated_subjects']==pop['total_subjects']==30 and not pop['failed_subjects']
        actual = {p['id']:p['value'] for p in report['model']['parameters']}
        actual.update(likelihood=pop['objective'],total=report['objective'])
        for key,value in expected.items():
            assert abs(actual[key]-value)<.000005, (name,key,value,actual[key])
        if name=='informed':
            prior = report['population_prior']
            assert prior['objective']=='map(LaplaceContinuous)'
            assert abs(prior['components']['population_prior']-1.3847445)<.000005

    run('dsl','export','base/model.json','-o','export.mantra')
    export = check('export.mantra')
    assert export['canonical_digest']==model['canonical_digest'] and len(export['builds'])==1
    shutil.copy(work/'base/model.json',work/'built.json')
    subprocess.run([sys.executable,HERE.parent/'authoring/prepare.py'],cwd=work,check=True)
    assert check('volume.mantra')['diagnostics'][0]['code']=='not_run'
    build('volume.mantra','volume')
    block, = read(work/'volume/model.json')['scientific_model']['random_effects']
    assert block['effects']==['etaCL','VOL_eta']
    assert abs(block['covariance'][1][1]-.04)<1e-12 and block['covariance'][0]==[.09,0]


if __name__=='__main__':
    if '--offline' in sys.argv:
        verify_listings()
    else:
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            replay()
        verify_listings()
    print('Checked model language listings and absorption comparison.')
