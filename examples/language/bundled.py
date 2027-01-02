"""Retain the shipped Lua, generated documents and call reports as one checked example."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FILES = HERE/'bundled'
# Module id, complete source document, and calls in document order.
EXAMPLES = {
    'mantra.transit': ('friberg-myelosuppression', ['transit']),
    'mantra.hmm': ('hmm-fev1-pro-bivariate', ['gaussian_emissions']*2),
    'mantra.irt': ('irt-mixed-item-3pl', ['three_parameter_logistic', 'ordered_logistic']),
}


def verify():
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    chapter=(ROOT/'chapters/model-language.qmd').read_text()
    atlas=(ROOT/'chapters/language-atlas.qmd').read_text()
    chapter=chapter.split('{#sec-language-modules}')[1].split('## Writing and using local extensions')[0]
    atlas=atlas.split('{#sec-atlas-extensions}')[1].split('## Local modules and lock files')[0]
    listing=(ROOT/'reference/language.md').read_text().split('## Extensions that come with MANTRA')[1]
    inventory=dict(re.findall(r'^### `(mantra\.\w+)` ([\d.]+)',listing,re.M))
    assert inventory.keys()==EXAMPLES.keys()
    for module,(slug,calls) in EXAMPLES.items():
        model=HERE/'modules'/(slug+'.mantra')
        lua=FILES/(module+'.lua')
        expanded=FILES/(module+'.expanded.mantra')
        report=json.loads((FILES/(module+'.json')).read_text())
        assert report['modules']==[dict(kind='dsl_extension',id=module,version=inventory[module],sha256=digest(lua))]
        assert report['document']==dict(path=model.name,sha256=digest(model))
        assert report['expanded_sha256']==digest(expanded)
        assert [c['declaration'] for c in report['calls']]==calls
        assert all(c['extension']==module and c['rows'] for c in report['calls'])
        assert set(re.findall(r'^      id = "([^"]+)"',lua.read_text(),re.M))==set(calls)
        assert 'mantra dsl extensions --source '+module in atlas
        for text in (chapter,atlas):
            assert model.name in text and module in text
        assert any(part in lua.read_text() for part in re.findall(r'^~~~lua\n(.*?)^~~~$',chapter,re.M|re.S))
    for text in (chapter,atlas):
        for kind,part in re.findall(r'^~~~(text|lua)\n(.*?)^~~~$',text,re.M|re.S):
            docs=list(FILES.glob('*.'+('lua' if kind=='lua' else 'mantra')))
            if kind=='text':
                docs.extend((HERE/'modules').glob('*.mantra'))
            assert any(part in p.read_text() for p in docs),part


def replay(refresh=False):
    binary=os.environ['MANTRA_BIN']
    src=Path(os.environ['MANTRA_SOURCE'])
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)

        def run(*args,fail=False):
            p=subprocess.run([binary,*args],cwd=work,capture_output=True)
            assert (p.returncode!=0)==fail,(args,p.stderr[-550:])
            return p.stderr+p.stdout if fail else p.stdout

        def retain(name,content):
            dest=FILES/name
            if refresh:
                FILES.mkdir(exist_ok=True)
                dest.write_bytes(content)
            assert dest.read_bytes()==content, f'Review {dest} against the pinned CLI'

        def package(file):
            return json.loads(run('model','check',file))['package_hash']

        catalog=run('dsl','extensions').decode()
        assert catalog.strip() in (ROOT/'reference/language.md').read_text()
        for module,(slug,_) in EXAMPLES.items():
            file=slug+'.mantra'
            assert (HERE/'modules'/file).read_bytes()==(src/'validation/model_text/extensions'/file).read_bytes()
            shutil.copy(HERE/'modules'/file,work)
            retain(module+'.lua',run('dsl','extensions','--source',module))
            run('dsl','check',file)
            expanded=module+'.expanded.mantra'
            report=module+'.json'
            run('dsl','expand',file,'-o',expanded,'--report',report)
            for name in (expanded,report):
                retain(name,(work/name).read_bytes())
            run('dsl','build',file,'--out-dir',module)
            assert (work/module/'expanded.mantra').read_bytes()==(work/expanded).read_bytes()
            run('dsl','build',expanded,'--out-dir',slug)
            expected=package(src/'examples/models'/slug/'model.json')
            assert package(work/module/'model.json')==package(work/slug/'model.json')==expected

        # Exercise each edit described in the text on a separate copy.
        def edit(module,changes):
            text=(work/(EXAMPLES[module][0]+'.mantra')).read_text()
            for old,new in changes:
                assert old in text,old
                text=text.replace(old,new)
            (work/'variant.mantra').write_text(text)

        edit('mantra.transit',[('Compartments = 3','Compartments = 2'),('4 / MTT','3 / MTT')])
        run('dsl','build','variant.mantra','--out-dir','two')
        two=(work/'two/expanded.mantra').read_text()
        assert 'State T3' not in two and 'KTR_i * (T2 - CIRC)' in two
        edit('mantra.hmm',[('State,        Mean,                 SD','State, SD'),
                           ('remission,    prediction,           SIG_F','remission, SIG_F'),
                           ('exacerbation, prediction + SHIFT_F, SIG_F','exacerbation, SIG_F'),
                           ('remission,    prediction,           SIG_P','remission, SIG_P'),
                           ('exacerbation, prediction + SHIFT_P, SIG_P','exacerbation, SIG_P')])
        run('dsl','expand','variant.mantra','-o','defaults.mantra')
        assert (work/'defaults.mantra').read_text().count('normal(mu = prediction, sigma = SIG_F)')==2
        edit('mantra.irt',[('LNG,  1.5,','LNG,  0,')])
        assert b'Discrimination' in run('dsl','check','variant.mantra',fail=True)
        assert math.isclose(0.5+0.5/(1+math.exp(2.197225)),0.55,abs_tol=1e-6)
    print('Verified the shipped Lua, five calls, three expanded packages and edits.')


if __name__=='__main__':
    replay('--refresh' in sys.argv)
    verify()
