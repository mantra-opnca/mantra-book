"""Produce fitting documents from the released example workflows and check selected builds."""
import argparse, concurrent.futures, hashlib, json, os, shutil, subprocess, tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'examples/library/studies'
INDEX=ROOT/'reference/studies.json'
EXE=os.environ.get('MANTRA_BIN','mantra')
FIELDS={'--max-iterations':'Max iterations','--threads':'Threads','--agq-nodes':'Quadrature nodes',
        '--agq-anchor':'Quadrature anchor','--optimizer':'Optimizer','--generic-ode-rtol':'ODE relative tolerance'}
PKPD='pkpd-composition'
MOD=ROOT/'examples/language/modules'
MODULES={'friberg-myelosuppression','hmm-fev1-pro-bivariate','irt-mixed-item-3pl'}

def run(cwd,*args):
    r=subprocess.run([EXE,*args],cwd=cwd,text=True,capture_output=True)
    if r.returncode:
        raise ValueError(f'{cwd.name} {args} {r.stderr[-850:]} {r.stdout[-220:]}')
    return r.stdout

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def jobs():
    for slug,e in json.loads((ROOT/'reference/model-library.json').read_text())['entries'].items():
        for w in e['workflows']:
            if w['args'][0]=='fit':
                name=slug if w['name']=='fit' else slug+'-'+w['name']
                yield name,slug,w

def filename(key):
    if key=='{model}': return 'model.json'
    if key=='{events}': return 'events.json'
    assert key.startswith('{dir}/') and '..' not in key
    return key[6:]

def model(work,src,name,starts):
    file=work/name
    shutil.copyfile(src/name,file)
    for k,v in starts.items():
        run(work,'model','set-parameter',name,k,'--value='+str(float(v)))
    return file

def compose(work,src,starts):
    # These are the four declared changes of the library study, with explicit child targets.
    mapping={'pk':{'CL':'pk.CL','V':'pk.V'},'pd':{'KOUT':'pd.KOUT','IC50':'pd.IC50'}}
    assert set(starts)=={s for row in mapping.values() for s in row.values()}
    spec=json.loads((src/'pkpd.composition.json').read_text())
    children=[]
    for c in spec['children']:
        key=c['namespace']
        part=model(work,src,key+'.model.json',{k:starts[v] for k,v in mapping[key].items()})
        c['semantic_hash']=json.loads(run(work,'model','check',part))['semantic_hash']
        children+=['--child',key+'='+part.name]
    (work/'ports.json').write_text(json.dumps(spec))
    run(work,'dsl','export','ports.json',*children,'-o','study.mantra')
    # The CLI fit edits the flattened package. Declare the child capabilities
    # so composition gives exactly the same list as that operation.
    for child,labels in [('pk','pk.one_compartment_linear, iiv.lognormal'),('pd','pk.generic_ode')]:
        doc=work/(child+'.mantra')
        header,rest=doc.read_text().split('\n',1)
        doc.write_text(header+'\n    Capabilities = '+labels+'\n'+rest)
    return (work/'study.mantra').read_text()

def make(job,source,refresh,replay):
    name,slug,w=job
    src=source/'examples/models'/slug
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)/name
        work.mkdir()
        _,pkg,events,*flags=w['args']
        shutil.copyfile(src/filename(events),work/'events.json')
        original=model(work,src,filename(pkg),w.get('start',{}))
        settings=[]
        extra=[]
        while flags:
            flag=flags.pop(0)
            if flag=='--no-uncertainty':
                settings.append('Uncertainty = none')
                continue
            value=flags.pop(0)
            if flag in ('--held-request','--population-prior'):
                extra.extend([flag,src/filename(value)])
            elif flag=='--output':
                assert value=='{out}'
            else:
                settings.append(FIELDS[flag]+' = '+value)
        text=(compose(work,src,w['start']) if slug==PKPD else run(work,'dsl','export',original,*extra))
        text='Default build = study\n\n'+text.strip()+'\n\nData cohort\n    Events = "events.json"\n\nFit settings analysis\n'
        text+=''.join('    '+row+'\n' for row in settings)
        text+='\nBuild study\n    Data = cohort\n    Fit settings = analysis\n'
        doc=work/'study.mantra'
        doc.write_text(text)
        run(work,'dsl','check',doc)
        run(work,'dsl','build',doc,'--out-dir','built')
        built=work/'built/model.json'
        assert json.loads(built.read_text())==json.loads(original.read_text()),name
        for key in ('package_hash','semantic_hash'):
            expected=json.loads(run(work,'model','check',original))[key]
            actual=json.loads(run(work,'model','check',built))[key]
            assert actual==expected,(name,key)
        for flag,ref in zip(extra[::2],extra[1::2]):
            actual=json.loads((work/'built'/('held.json' if flag=='--held-request' else 'prior.json')).read_text())
            expected=json.loads(ref.read_text())
            for item in (actual,expected):item.pop('description',None)
            assert actual==expected,(name,flag)
        if replay:
            run(work,'dsl','fit',doc,'--output','result.json')
            import examples as harness
            report=json.loads((work/'result.json').read_text())
            expected=json.loads((src/'expected'/(w['name']+'.json')).read_text())
            errors=harness.compare(expected,json.loads(json.dumps(harness.summarize(w,report))),w['rtol'],w['atol'])
            assert not errors,(name,errors[:3])
        files={}
        for file in [*work.glob('*.mantra'),work/'events.json']:
            dest=DIR/name/file.name
            if refresh:
                dest.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(file,dest)
            assert file.read_bytes()==dest.read_bytes(),name
            files[file.name]=digest(file)
        return name,dict(slug=slug,workflow=w['name'],files=files)

def check():
    data=json.loads(INDEX.read_text())
    assert [(k,v['slug'],v['workflow']) for k,v in data.items()]==[(k,s,w['name']) for k,s,w in jobs()]
    chapter=(ROOT/'chapters/model-library.qmd').read_text()
    assert f"{len(data)} population fitting exercises across {len({v['slug'] for v in data.values()})} examples" in chapter
    assert {p.stem for p in MOD.glob('*.mantra')}==MODULES
    assert MODULES <= data.keys()
    expected=set()
    for name,v in data.items():
        assert {'study.mantra','events.json'} <= v['files'].keys()
        if name==PKPD:
            assert {'pk.mantra','pd.mantra'} <= v['files'].keys()
            assert 'Connect pk.CP -> pd.CP_IN' in (DIR/name/'study.mantra').read_text()
        for f,h in v['files'].items():
            p=DIR/name/f
            assert digest(p)==h,p
            expected.add(p)
    assert expected=={p for p in DIR.glob('*/*') if p.is_file()}
    return data

def package(folder,data):
    shutil.copytree(MOD,folder/'modules')
    for name,v in data.items():
        with ZipFile(folder/(name+'.zip'),'w',ZIP_DEFLATED) as kit:
            for f in v['files']:
                kit.write(DIR/name/f,f)
            for f in ['LICENSE','NOTICE']:
                kit.write(DIR/f,f)

if __name__=='__main__':
    import sys
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path)
    p.add_argument('--refresh',action='store_true')
    p.add_argument('--replay',action='store_true')
    args=p.parse_args()
    if args.source:
        src=args.source.resolve()
        sys.path.insert(0,str(src/'examples/tools'))
        if args.refresh: DIR.mkdir(exist_ok=True)
        for f in ['LICENSE','NOTICE']:
            if args.refresh: shutil.copyfile(src/f,DIR/f)
            assert digest(src/f)==digest(DIR/f)
        data={}
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            pending=[pool.submit(make,j,src,args.refresh,args.replay) for j in jobs()]
            failed=[]
            for future in pending:
                try:
                    key,value=future.result()
                    print('Verified',key,flush=True)
                    data[key]=value
                except Exception as err:
                    print('FAILED',err,flush=True)
                    failed.append(err)
            if failed: raise failed[0]
        if args.refresh: INDEX.write_text(json.dumps(data,indent=2,sort_keys=False)+'\n')
        assert data==check()
    else:
        assert not (args.refresh or args.replay)
    print('Study documents checked',len(check()))
