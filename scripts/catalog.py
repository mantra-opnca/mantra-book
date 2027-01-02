"""Collect public parser metadata without environment, build paths or private project records."""
import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
SNAPSHOT=ROOT/'reference/catalog.json'


def local_binary(source):
    return os.environ.get('MANTRA_BIN')



def clean(text):
    s=' '.join((text or '').split())
    s=re.sub(r'\([^()]*?(?:#\d+|docs/|validation/)[^()]*?\)', '',s)
    s=re.sub(r'(?:issues? |[Ss]ee )?#\d+', '', s)
    s=re.sub(r'(?i)(?:see |in )?`?(?:docs|validation|crates|schemas|fixtures|bindings|examples)/[\w./-]+`?', '',s)
    s=re.sub(r'\s+([,.):;])',r'\1',s)
    s=re.sub(r'\(\s*\)|\(\s*,\s*\)|\[\s*\]', '', s)
    s=re.sub(r'\s{2,}', ' ',s)
    s=re.sub(r'^Issue(?: \(gate G1\))?:? +', '', s)
    s=s.replace('not yet for','not for').replace('the model stores now','stored in the model')
    return s.strip(' ,;')


def collect(exe):
    def call(*args):
        return json.loads(subprocess.check_output([exe,*args],text=True))
    commands=call('commands')
    docs=call('document','schemas','--format','json')
    def entry(c):
        args=[]
        for a in c['arguments']:
            r={k:v for k,v in a.items() if k in ('id','long','positional','action','value_type','value_name',
               'required','min_values','max_values','default_values','possible_values','documents','not_a_document')
               and v is not None and v!=[]}
            if a.get('help'):
                r['help']=clean(a['help'])
            args.append(r)
        # The commands export omits flags inherited from the DSL parent.
        if c.get('name','').startswith('dsl ') and not any(a.get('long')=='trust-project' for a in args):
            help_text=subprocess.check_output([exe,*c['name'].split(),'--help'],text=True)
            if re.search(r'^\s+--trust-project\s*$',help_text,re.M):
                args.append(dict(action='set_true',default_values=['false'],id='trust_project',long='trust-project',
                                 max_values=0,min_values=0,required=False,value_name='TRUST_PROJECT',
                                 value_type='logical',help='Allow the project Lua configuration and modules to run. Review the files before granting trust.'))
        return dict(about=clean(c['about']),result=c['result'],interactive=c['interactive'],arguments=args)
    return dict(version=commands['version'],commands={
        'global':entry(dict(about='Common options for MANTRA commands.',result='settings',
                            interactive=False,arguments=commands['global'])),
        **{c['name']:entry(c) for c in commands['commands']}},
        documents={d['key']:{k:(clean(d[k]) if k=='title' else d[k]) for k in ('schema_id','title','role','authoring','legacy_versions')
                               if k in d} for d in docs['entries']})


def validate(data):
    text=json.dumps(data)
    for forbidden in [r'/Users/',r'/private/',r'/home/',r'/tmp/',r'\b(?:crates|docs|validation)/',r'github\.com/',r'#[0-9]{2,}']:
        match=re.search(forbidden,text)
        if match:
            raise ValueError('Review catalog source near '+text[match.start()-35:match.end()+60])
    for name,c in data['commands'].items():
        names=set()
        for a in c['arguments']:
            assert a['id'] not in names,(name,a['id'])
            names.add(a['id'])
            assert a.get('long') or a.get('positional'),(name,a)
            assert not (set(a.get('documents',[]))-data['documents'].keys()),(name,a)
    assert len(data['commands'])>1 and data['documents']


def drift(snapshot, fresh):
    for group in ['commands','documents']:
        before,after=snapshot[group],fresh[group]
        for key in sorted(before.keys()|after.keys()):
            if before.get(key)==after.get(key):
                continue
            if key not in before or key not in after or group=='documents':
                yield group+' '+key+(' added' if key not in before else ' removed' if key not in after else ' changed')
                continue
            a,b=[{item['id']:item for item in catalog[key]['arguments']} for catalog in [before,after]]
            changes=[k for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
            yield 'mantra '+key+' changed '+(', '.join(changes) or 'description, result or ordering')
    if snapshot['version']!=fresh['version']:
        yield 'version changed'


def check_binary(exe,source=None):
    stored=json.loads(SNAPSHOT.read_text())
    actual=collect(exe)
    validate(actual)
    changes=list(drift(stored,actual))
    if changes:
        raise SystemExit('Update the atlas and check the affected examples.\n'+'\n'.join(changes))
    if source:
        r=(source/'bindings/r/R/commands.R').read_text()
        wrappers=set(re.findall(r'^(mantra_\w+) <- function',r,re.M))
        for name,cmd in stored['commands'].items():
            if name=='global':
                continue
            assert (r_name(name) in wrappers)==has_r(name,cmd),name
        verify_sources(source)
    import artifact_fields
    artifact_fields.verify_binary(exe,stored['documents'])
    artifact_fields.examples(stored['documents'],exe)
    print('Command and document catalogs match the executable.')


# Confirm these exceptions against the committed R package on every source check.
# A new wrapper or a missing one stops the check until the atlas is reviewed.
CLI_ONLY = {'schema', 'global', 'dsl check', 'dsl build', 'dsl builds', 'dsl fmt', 'dsl export', 'dsl reference', 'dsl fit', 'dsl expand', 'dsl restore', 'dsl extensions', 'dsl lock'}


def has_r(name,cmd):
    return name not in CLI_ONLY and not cmd['interactive']


def r_name(name):
    return 'mantra_'+re.sub('[- ]','_',name)


def source_record(path):
    # Record only a digest for each input family, never private paths or repository identity.
    families={'command implementation':'crates/mantra-cli/src/**/*.rs',
              'schema definitions':'schemas/*.json','R interface':'bindings/r/R/commands.R',
              'methods':'docs/references/methods.json',
              'bibliography':'docs/references/bibliography.json',
              'document guidance':'docs/document-authoring.md',
              'execution guidance':'docs/execution-contract.md',
              'interchange guidance':'docs/exchange.md',
              'job guidance':'docs/job-contract.md',
              'project guidance':'docs/project-guide.md',
              'network guidance':'docs/neural-networks.md',
              'terminal guidance':'docs/tui.md',
              'agent guidance':'docs/agents.md',
              'posterior guidance':'docs/posterior-sampling.md',
              'outcome guidance':'docs/cli-output.md',
              'design guidance':'docs/experimental-design.md',
              'decision guidance':'docs/decision-analysis.md',
              'limit guidance':'docs/observation-limits.md',
              'model guidance':'docs/model-ir.md'}
    result={}
    for name,pattern in families.items():
        files=sorted(path.glob(pattern))
        assert files,pattern
        h=hashlib.sha256()
        for f in files:
            h.update(f.relative_to(path).as_posix().encode()+b'\0'+hashlib.sha256(f.read_bytes()).digest())
        result[name]=h.hexdigest()
    return result


def verify_sources(source):
    saved=json.loads((ROOT/'reference/inputs.json').read_text())
    changed=[k for k,v in source_record(source).items() if saved.get(k)!=v]
    if changed:
        raise SystemExit('Review affected appendices and rerun the catalog check with a fresh build. Changed inputs: '+', '.join(changed))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mantra')
    p.add_argument('--source',type=Path)
    p.add_argument('--refresh',action='store_true')
    opts=p.parse_args()
    opts.mantra=opts.mantra or local_binary(opts.source)
    if not opts.mantra:
        p.error('Build MANTRA or set MANTRA_BIN to the matching executable')
    if opts.refresh:
        if not opts.source:
            p.error('--refresh requires --source pointing at the corresponding MANTRA source tree')
        data=collect(opts.mantra)
        validate(data)
        SNAPSHOT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        import artifact_fields
        artifact_fields.verify_binary(opts.mantra,data['documents'],refresh=True)
        inputs=source_record(opts.source)
        inputs['snapshot']=hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
        (ROOT/'reference/inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')
    check_binary(opts.mantra,opts.source)
