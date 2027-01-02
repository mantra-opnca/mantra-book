"""Exercise local DSL modules and modeling projects in an isolated copy of the lab."""
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
LAB = HERE/'lab'
FILES = ['model.mantra', 'mantra.lua', 'mantra.lock', 'modules/lab.lua', 'modules/assay.lua']


def excerpts(kind):
    text=(HERE.parents[1]/'chapters/model-language.qmd').read_text().split('{#sec-local-extension}')[1]
    return re.findall(r'^~~~'+kind+r'\n(.*?)^~~~$',text,re.M|re.S)


def verify():
    assert excerpts('lua')==[(LAB/file).read_text() for file in ('mantra.lua','modules/assay.lua')]
    for block in excerpts('text'):
        assert block in (LAB/'model.mantra').read_text() or block in (HERE/'oral.mantra').read_text(),block
    lock=json.loads((LAB/'mantra.lock').read_text())
    assert lock['configuration_sha256']==sha256((LAB/'mantra.lua').read_bytes()).hexdigest()
    pins={item['id']:item for item in lock['modules']}
    assert set(pins)=={'mantra.transit','mantra.hmm','mantra.irt','lab.exponential','lab.assay'}
    for name,pin in pins.items():
        path=LAB/pin['path'] if 'path' in pin else HERE/'bundled'/(name+'.lua')
        assert sha256(path.read_bytes()).hexdigest()==pin['sha256'],name


def replay():
    verify()
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        source=shutil.copytree(LAB,work/'source')
        shutil.copyfile(HERE.parent/'oral/events.json',work/'events.json')

        def run(*args,fail=None):
            p=subprocess.run([os.environ['MANTRA_BIN'],*args],cwd=work,text=True,capture_output=True)
            if fail is None:
                assert p.returncode==0,(args,p.stderr[-500:])
            else:
                assert p.returncode and fail in p.stderr+p.stdout,(args,p.stderr[-500:],p.stdout[:240])
            return p.stdout

        def project(command,*args,store='trial'):
            return json.loads(run('project',command,'--project',store,*args))

        def load(path):
            return json.loads((work/path).read_text())

        trust='--trust-project'
        doc='source/model.mantra'
        check=['dsl','check',doc,trust]
        lock=source/'mantra.lock'
        initial=lock.read_bytes()
        lock.unlink()
        run(*check,fail='mantra.lock')
        run('dsl','lock','source',fail=trust)
        run('dsl','lock','source',trust)
        assert lock.read_bytes()==initial
        run('dsl','lock','source/modules',trust)
        assert lock.read_bytes()==initial
        for action in ('check','expand'):
            run('dsl',action,doc,fail=trust)
        run(*check)
        catalog=run('dsl','extensions','source',trust)
        assert 'lab.exponential' in catalog and 'lab.assay' in catalog
        run('dsl','extensions','--source','lab.assay',fail='no extension')
        run('dsl','expand',doc,trust,'-o','expanded.mantra','--report','report.json')
        assert {m['id'] for m in load('report.json')['modules']}=={'lab.exponential','lab.assay'}
        for block in excerpts('text'):
            assert block in (source/'model.mantra').read_text() or block in (work/'expanded.mantra').read_text()
        run('dsl','build','expanded.mantra','--build','fixed','--out-dir','plain')
        expected=json.loads((HERE.parent/'oral/model.json').read_text())
        assert load('plain/model.json')==expected
        for build,objective in [('fixed',-57.1585342),('informed',-195.931)]:
            run('dsl','fit',doc,'events.json',trust,'--build',build,'--out-dir','builds/'+build,
                '--keep-source','--bundle',build+'-run','--output',build+'.json')
            result=load(build+'.json')
            assert result['converged'] and math.isclose(result['objective'],objective,abs_tol=0.0005)
            folder=work/'builds'/build
            assert load(folder/'model.json')==expected
            assert {m['id'] for m in load(folder/'manifest.json')['extensions']}=={'lab.assay','lab.exponential'}
            assert (folder/'expanded.mantra').read_bytes()==(work/'expanded.mantra').read_bytes()
            assert not (folder/'project.json').exists()

        run('project','init','trial','--name','Oral')
        first=project('add-build','builds/fixed')
        second=project('add-build','builds/informed')
        assert first['revision_id']==second['revision_id']
        assert not first['revisions'][0]['known'] and second['revisions'][0]['known']
        before=project('ls')
        assert len(before['revisions'])==1 and not before['analyses'] and not before['attempts']
        for name in ('fixed','informed'):
            attempt=project('record-attempt','--bundle',name+'-run')
            assert attempt['scientific_status']=='success'
        history=project('ls')
        assert len(history['revisions'])==1 and len(history['analyses'])==len(history['attempts'])==2
        assert {a['model'] for a in history['analyses']}=={first['revision_id']}
        assert {k for a in history['analyses'] for k in a['requests']} >= {'held_request','population_prior'}
        assert len({a['analysis_id'] for a in project('runs')['rows']})==2
        run('project','init','replication','--name','Replication')
        project('record-attempt','--bundle','fixed-run',store='replication')
        other=project('ls',store='replication')
        assert len(other['revisions'])==len(other['analyses'])==len(other['attempts'])==1
        run('dsl','restore','--bundle','fixed-run','--with-dependencies','-o','recovered/model.mantra')
        for name in FILES:
            assert (work/'recovered'/name).read_bytes()==(LAB/name).read_bytes()
        run('dsl','check','recovered/model.mantra',trust)

        # The closest marker wins, even if that configuration has no lock yet.
        nested=source/'models'
        nested.mkdir()
        model=nested/'alternative.mantra'
        model.write_text((source/'model.mantra').read_text().replace('Build fixed','Build sensitivity'))
        target=['dsl','check','source/models/alternative.mantra',trust]
        run(*target)
        assert lock.read_bytes()==initial
        config=nested/'mantra.lua'
        config.write_text('return { language = "1" }\n')
        run(*target,fail='mantra.lock')
        config.unlink()
        model.write_text(model.read_text().replace('Use DSL extension lab.assay\n',''))
        run(*target,fail='Constant assay error')
        for file in ('modules/assay.lua','mantra.lua'):
            old=load(lock)
            with (source/file).open('a') as handle:
                handle.write('\n-- review edit\n')
            run(*check,fail='mantra.lock')
            assert load(lock)==old
            run('dsl','lock','source',trust)
            assert load(lock)!=old
            run(*check)
        run('dsl','build',doc,trust,'--build','fixed','--out-dir','edited')
        assert load('edited/model.json')==expected
        assert project('add-build','edited')['revision_id']==first['revision_id']
        print('Verified module discovery, lock changes, two analyses of one revision, a second project and source restoration.')


if __name__=='__main__':
    replay()
