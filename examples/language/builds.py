"""Reproduce the Chapter 6 swaps and Appendix L build matrix in an empty directory."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CHAPTER = (ROOT/'chapters/model-language.qmd').read_text().split('{#sec-exchange-requests}')[1].split('## A model assembled')[0]
ATLAS = (ROOT/'chapters/language-atlas.qmd').read_text().split('{#sec-requires}')[1].split('## Checking a document')[0]
FILES = ('choices','inherit','extensions','expand')
BUILDS = {
    'choices': 'combined:chosen base:original fixed volume sensitivity',
    'inherit': 'base:inherited explicit unpenalized:free alternate inheritedMeans replacedMeans meansOnly',
    'extensions': 'iov shortStudy learned flexible learnedVisits weightOnly frem joint',
    'expand': 'volume:smallSD broadVolume:largeSD',
}
FREM = {'inheritedMeans','replacedMeans','meansOnly','weightOnly','frem','joint'}
MEANS = ['mean_size','MU_AGE']
HOLDS = {
    'chosen':['V'], 'fixed':['KA'], 'volume':['V'], 'sensitivity':['V'],
    'inherited':['V'], 'explicit':['V'], 'alternate':['Ka'],
    'inheritedMeans':MEANS+['V'], 'replacedMeans':MEANS+['Ka'], 'meansOnly':MEANS,
    'weightOnly':['mean_size'], 'frem':MEANS, 'joint':MEANS+['Ka'],
}
PRIORS = {'chosen':('KA',0.2),'sensitivity':('KA',0.5),'inherited':('CL',1),
          'explicit':('CL',1),'alternate':('CL',0.5)}
FITS = {'volume':(1.954,4.647),'combined':(1.917,4.648),'sensitivity':(1.948,4.648)}


def read(path):
    return json.loads(Path(path).read_text())


def cases():
    for doc,rows in BUILDS.items():
        for item in rows.split():
            name,_,folder=item.partition(':')
            args=['dsl','build',doc+'.mantra']
            if name!='combined':
                args.extend(['--build',name])
            if name in FREM:
                args.extend(['--events','frem-events.json'])
            yield doc,name,folder or name,args+['--out-dir',folder or name]


def verify_text(source):
    docs={n:(HERE/(n+'.mantra')).read_text() for n in FILES}
    for part in re.findall(r'^~~~text\n(.*?)^~~~$',ATLAS,re.M|re.S):
        assert any(part in doc for doc in [*docs.values(),(HERE/'study.mantra').read_text(),
                                           (HERE/'exposure/auc.mantra').read_text()]),part
    commands=ATLAS.replace(' \\\n  ',' ')
    for doc,name,folder,args in cases():
        assert 'mantra '+' '.join(args)+'\n' in commands,folder
    for doc,text in docs.items():
        names={n for f,n,_,_ in cases() if f==doc}
        assert set(re.findall(r'^Build (\w+)',text,re.M))==names-{'base'},doc
    for name,(ka,cl) in FITS.items():
        assert f'| `{name}` |' in CHAPTER and f'| {ka:.3f} | {cl:.3f} |' in CHAPTER
    # Require an exercised selection for each form in the executable's Build table.
    forms=(ROOT/'reference/language.md').read_text().split('### `Build NAME`')[1].split('```text\n')[1].split('```')[0]
    docs['study']=(HERE/'study.mantra').read_text()
    docs['pkpd']=(ROOT/'examples/library/studies/pkpd-composition/study.mantra').read_text()
    rows='\n'.join(block for text in docs.values() for block in re.findall(r'^Build \w+\n((?:    .+\n)+)',text,re.M))
    for form in forms.splitlines():
        pattern=re.escape(form).replace('NAME',r'[\w-]+')
        assert re.search('^    '+pattern+'$',rows,re.M),form
    guide=(ROOT/'reference/language-values.txt').read_text().split('@model\n')[1].split('@parameters')[0]
    for directory in [HERE,ROOT/'examples/library/dsl',ROOT/'examples/translation/atlas']:
        for path in directory.glob('*.mantra'):
            for listing in re.findall(r'^    Capabilities = (.*(?:\n        .*)*)',path.read_text(),re.M):
                if listing=='nothing':
                    assert 'Capabilities = nothing' in guide
                    continue
                for label in listing.split(','):
                    assert '`'+label.strip()+'`' in guide,(path,label)
    if source:
        digest,path=(HERE/'capabilities.sha256').read_text().strip().split()
        code=(source/path).read_bytes()
        assert sha256(code).hexdigest()==digest,'Review the Model entry against '+path
        labels=set(re.findall(r'"((?:pk|clock|events|units|covariate|iiv|processed)\.[a-z_]+)"',code.decode()))
        schema=read(source/'schemas/model-package.schema.json')
        defs=schema.get('$defs',schema.get('definitions'))
        for choice in defs['AdministrationRoute']['oneOf']:
            labels.update('route.'+v for v in choice.get('enum',[choice.get('const')]))
        for name in ('OneCompartmentRoutes','MatrixExponentialRoutes','TransitRoutes'):
            labels.update('route.'+v for v in defs[name]['properties'])
        assert all('`'+label+'`' in guide for label in labels),labels
        assert read(HERE/'frem-events.json')==read(source/'examples/models/frem-covariates/events.json')


def run(*args,status=0):
    result=subprocess.run([os.environ.get('MANTRA_BIN','mantra'),*args],text=True,capture_output=True)
    assert result.returncode==status,(args,result.stdout,result.stderr)
    return result.stdout


def capabilities():
    original=(HERE/'oral.mantra').read_text()
    derived=['iiv.lognormal','pk.one_compartment','route.extravascular_first_order']
    hashes=set()
    packages=set()
    for name,labels in [('empty',[]),('derived',derived),('listed',['pk.one_compartment']),
                        ('unrelated',['route.iv_bolus']),('custom',['example.custom'])]:
        new='' if name=='derived' else '    Capabilities = '+(', '.join(labels) or 'nothing')+'\n'
        filename=name+'.mantra'
        Path(filename).write_text(original.replace('    Capabilities = nothing\n',new))
        report=json.loads(run('dsl','check',filename,'--format','json'))
        hashes.add(report['semantic_hash'])
        packages.add(report['canonical_digest'])
        run('dsl','build',filename,'-o',name+'.json')
        package=read(name+'.json')
        assert package['capability_requirements']==labels
        assert package['scientific_model']==read(HERE.parent/'oral/model.json')['scientific_model']
        exported=run('dsl','export',name+'.json')
        assert ('Capabilities =' in exported)==(name!='derived')
    assert len(hashes)==1 and len(packages)==5
    renal=ROOT/'examples/library/dsl/time-varying-renal-function.mantra'
    assert 'covariate.time_invariant' in json.loads(run('dsl','build',renal))['capability_requirements']


def verify_outputs():
    for _,name,folder,args in cases():
        run(*args)
        out=Path(folder)
        manifest=read(out/'manifest.json')
        assert manifest['build']['name']==name
        for f in manifest['artifacts']:
            assert sha256((out/f['path']).read_bytes()).hexdigest()==f['sha256']
        for file,flag,wanted in [('held.json','--held-request',HOLDS),('prior.json','--population-prior',PRIORS)]:
            assert (out/file).exists()==(flag in manifest['fit_command'])==(folder in wanted),folder
        if folder in HOLDS:
            held=read(out/'held.json')['held']
            assert sorted(t['id'] for t in held)==sorted(HOLDS[folder]),folder
        if folder in PRIORS:
            factor,=read(out/'prior.json')['factors']
            assert (factor['parameter'],factor['family']['dispersion']['sd'])==PRIORS[folder]
        package=read(out/'model.json')
        model=package['scientific_model']
        if folder in ('chosen','original','fixed','volume','sensitivity'):
            assert package==read('empty.json')
        if folder in ('iov','shortStudy','learnedVisits'):
            group,=model['iov_lumped']
            assert len(group['group_etas'])==group['max_groups']==(2 if folder=='shortStudy' else 3)
        if folder in ('learned','flexible','learnedVisits'):
            network,=model['networks']
            assert network['layers'][0]['width']==(4 if folder=='flexible' else 2)
            assert len(model['parameters'])==5+(13 if folder=='flexible' else 7)
        if folder=='learnedVisits':
            assert manifest['build']['sections']==['Create network size','Add lumped occasion variability clearance']
            expr=next(r['expression'] for r in model['individual_parameters'] if r['id']=='CL_i')
            assert any(a['op']=='network' for a in expr['args'])
            assert all(e in json.dumps(expr) for e in group['group_etas'])
        if folder in FREM:
            assert [r['covariate'] for r in model['frem']['covariates']]==(['WT'] if folder=='weightOnly' else ['WT','AGE'])
        if folder in ('smallSD','largeSD'):
            assert (out/'report-1.json').is_file()
            block,=model['random_effects']
            assert block['effects']==['etaCL','VOL_eta']
            assert math.isclose(block['covariance'][1][1],.04 if folder=='smallSD' else .16)


def compare_fits():
    for name,expected in FITS.items():
        folder='chosen' if name=='combined' else name
        args=read(Path(folder)/'manifest.json')['fit_command'][1:]
        args[args.index('EVENTS.json')]=str(HERE.parent/'oral/events.json')
        run(*args,'--threads','1','--max-iterations','100','--output',name+'.fit.json')
        report=read(name+'.fit.json')
        pop=report['population_evaluation']
        assert report['converged'] and pop['evaluated_subjects']==pop['total_subjects']==30 and not pop['failed_subjects']
        params={p['id']:p['value'] for p in report['model']['parameters']}
        assert params['V']==30 and tuple(round(params[k],3) for k in ('KA','CL'))==expected,name


def refusals():
    for name,before,after,code in [
        ('choices','Held parameters = fixedAbsorption','Held parameters = absorptionStudy','wrong_class'),
        ('choices','Model = single-oral-dose','Component = oral','unknown_field'),
        ('choices','Model = single-oral-dose','Model = different','unknown_build'),
        ('choices','Model = single-oral-dose','Held parameters = fixedVolume','duplicate_field'),
        ('choices','Model = single-oral-dose\n    Held parameters = fixedVolume','Held parameters = fixedAbsorption','held_prior'),
        ('inherit','rate instead of base\n','rate\n','inherited'),
        ('extensions','absorption and generated','absorption','generated')]:
        text=Path(name+'.mantra').read_text()
        assert text.count(before)==1,before
        Path('probe.mantra').write_text(text.replace(before,after))
        diagnostics=json.loads(run('dsl','check','probe.mantra','--format','json',status=1))['diagnostics']
        assert code in [d['code'] for d in diagnostics],(code,diagnostics)
    Path('same.mantra').write_text(Path('choices.mantra').read_text().replace('absorptionStudy','fixedVolume'))
    run('dsl','check','same.mantra')
    run('dsl','build','expand.mantra',status=1)


def replay():
    for name in FILES:
        shutil.copy(HERE/(name+'.mantra'),'.')
        run('dsl','fmt',name+'.mantra','--check')
    shutil.copy(HERE/'frem-events.json','.')
    capabilities()
    shutil.copy('empty.json','built.json')
    for script in [HERE.parent/'authoring/prepare.py',HERE/'broader.py']:
        subprocess.run([sys.executable,script],check=True)
    for name in FILES:
        run('dsl','builds',name+'.mantra')
        run('dsl','check',name+'.mantra')
    verify_outputs()
    compare_fits()
    refusals()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--offline',action='store_true')
    options=parser.parse_args()
    verify_text(options.source)
    if not options.offline:
        with tempfile.TemporaryDirectory() as temp:
            cwd=Path.cwd()
            try:
                os.chdir(temp)
                replay()
            finally:
                os.chdir(cwd)
    print('Verified build examples and capability declarations.')
