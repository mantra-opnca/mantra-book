"""Create readable shell listings and check them without running the MANTRA example suite."""
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT/'examples/library'
INDEX = ROOT/'reference/construction.json'
DSL = BOOK/'dsl'
# An export refusal needs a reviewed diagnostic fragment and a reader-facing explanation.
# Key by (library slug, package filename). Any new or resolved refusal fails the check.
UNAVAILABLE = {}
ORAL = 'one-compartment-oral'
NEURAL = 'neural-covariate-effect'
COMPOSE = 'pkpd-composition'
FREM = 'frem-covariates'
VIRAL = 'viral-kinetics-target-cell-limited'
# docs/model-authoring.md describes the derived capability labels. They appear in
# inspect, but are outside the semantic hash. Keep this finite list explicit.
ORAL_LABELS = ['pk.one_compartment','route.extravascular_first_order','iiv.lognormal']
LABELS = {
    ORAL: {'model.json': ORAL_LABELS},
    NEURAL: {'model.json': ORAL_LABELS+['covariate.time_invariant','model.neural_network']},
    COMPOSE: {'pk.model.json':['pk.one_compartment_linear'], 'pd.model.json':['pk.generic_ode'],
              'model.json':['pk.generic_ode']},
    VIRAL: {'model.json':['pk.generic_ode']},
    'model-events-rescue-dosing': {'model.json':['iiv.lognormal','pk.generic_ode']},
}
INPUTS = {COMPOSE: ('pkpd.composition.json',), FREM: ('events.json','construction-request.json')}
EXTRA = {COMPOSE: ('pk.model.json','pd.model.json'), 'site-level-effects': ('naive.model.json',)}


def capture(script, slug):
    """Expand the reviewed library loops and helper functions during explicit refresh only.

    Record argument boundaries directly, without parsing shell syntax or tracing an environment.
    Relative MODEL and stub paths make the export independent of the maintainer checkout.
    """
    with tempfile.TemporaryDirectory() as tmp:
        recorder = Path(tmp)/'record'
        recorder.write_text("#!/bin/sh\nprintf '%s\\0' \"$@\" >> argv\nprintf '\\036' >> argv\n")
        recorder.chmod(0o700)
        subprocess.run(['sh',script.resolve()],cwd=tmp,check=True,timeout=20,
                       env={'PATH':os.defpath,'MANTRA':'./record','MODEL':'model.json'})
        records = (Path(tmp)/'argv').read_bytes().split(b'\x1e')
    result = []
    prefix = 'examples/models/'+slug+'/'
    for record in records[:-1]:
        tokens = [s.decode().removeprefix('./') for s in record.split(b'\0')[:-1]]
        # Every published run starts in a fresh directory.
        if tokens[:2]==['model','new'] and '--force' in tokens:
            tokens.remove('--force')
        result.append(['{dir}/'+s[len(prefix):] if s.startswith(prefix) else s for s in tokens])
    return result


def book_steps(slug):
    lines = (BOOK/(slug+'.txt')).read_text().splitlines()
    steps = [shlex.split(s) for s in lines if s.strip()]
    if slug==NEURAL:
        base = book_steps(ORAL)
        base[0][-1] = 'neural-covariate-oral-one-compartment'
        steps = base+steps
    if slug==COMPOSE:
        steps.append(['compose','{dir}/pkpd.composition.json','--child','pk=pk.model.json',
                      '--child','pd=pd.model.json','--output','model.json','--record','construction.json'])
    return steps


def refresh(models,source):
    records = {}
    for slug,e in models.items():
        if e['authoring']:
            upstream = source/'examples/models'/slug/'build.sh'
            steps = capture(upstream,slug)
            records[slug] = dict(script=sha256(upstream.read_bytes()).hexdigest(), steps=steps)
        else:
            steps = book_steps(slug)
            records[slug] = dict(steps=steps)
        e['steps'] = steps
        records[slug]['listing'] = sha256(script(e).encode()).hexdigest()
    verify(models,source,refresh=True)
    DSL.mkdir(exist_ok=True)
    for slug,e in models.items():
        records[slug]['dsl']={}
        for name,rec in e['dsl'].items():
            text=rec.pop('text',None)
            if text is not None:
                (DSL/rec['file']).write_text(text)
            records[slug]['dsl'][name]=rec
    INDEX.write_text(json.dumps(records,indent=1,ensure_ascii=False)+'\n')


def attach(models):
    from atlas import CMD, COMMAND
    records = json.loads(INDEX.read_text())
    assert set(models)==set(records), 'Review added or removed models and refresh book construction recipes'
    files=set()
    for slug,e in models.items():
        record = records[slug]
        e['dsl']=record['dsl']
        assert list(e['dsl'])==['model.json',*EXTRA.get(slug,())],slug
        for name,rec in e['dsl'].items():
            assert rec['input']==e['inputs'][name],(slug,name)
            reason=UNAVAILABLE.get((slug,name))
            if reason:
                assert rec==dict(input=e['inputs'][name],reason=reason[1]),slug
                continue
            assert rec['file']==filename(slug,name) and rec['file'] not in files
            files.add(rec['file'])
            text=(DSL/rec['file']).read_text()
            assert sha256(text.encode()).hexdigest()==rec['sha256'],rec['file']
            assert all(re.fullmatch('[0-9a-f]{64}',rec[k]) for k in ('semantic_hash','package_hash'))
            if name=='model.json':
                assert rec['semantic_hash']==e['semantic_hash'],slug
            rec['text']=text
        steps = record['steps']
        if e['authoring']:
            assert record['script']==e['inputs']['build.sh'], slug
        else:
            assert steps==book_steps(slug), slug
        assert steps[0][:2]==['model','new'],slug
        names = []
        for args in steps:
            command = COMMAND.match(' '.join(args))[0]
            assert command.startswith('model ') or command in ('compose','frem construct'),command
            flags = {'--'+a['long'] for c in ('global',command)
                     for a in CMD[c]['arguments'] if a.get('long')}
            for arg in args:
                if arg.startswith('--') and arg!='--':
                    assert arg.split('=')[0] in flags, (slug,command,arg)
                if '{dir}' in arg:
                    assert arg in ['{dir}/'+s for s in INPUTS.get(slug,())]
                assert not any(c in arg for c in ('\r','\0','../','/Users/','/private/')),slug
            names.append(command)
        assert re.fullmatch('[0-9a-f]{64}',e['semantic_hash'])
        e['steps'] = steps
        assert record['listing']==sha256(script(e).encode()).hexdigest(), f'Recheck build for {slug}'
        e['build_commands'] = list(dict.fromkeys(names+['model check']))
    assert files=={p.name for p in DSL.glob('*.mantra')},'Missing or stale model sources'


def filename(slug,name):
    suffix=name.removesuffix('model.json').rstrip('.')
    return slug+('-'+suffix if suffix else '')+'.mantra'


def command(args):
    """Wrap at option boundaries, never in a quoted argument."""
    line = 'mantra'
    lines = []
    for arg in args:
        word = '"$d/'+arg[6:]+'"' if arg.startswith('{dir}/') else shlex.quote(arg)
        if arg.startswith('--') and len(line)>42:
            lines.append(line)
            line = '  '+word
        else:
            line += ' '+word
    return ' \\\n'.join([*lines,line])


def phase(args):
    if args[0]=='compose':
        return 'Connect the PK output to the PD input'
    if args[0]=='frem':
        return 'Estimate the covariate block from the event data'
    verb = args[1]
    if verb=='new':
        return 'Start '+args[2]+' with an empty model'
    if verb in ('remove-effect','rename') or 'naive.model.json' in args:
        return 'Construct the comparison without a site effect'
    if verb in ('add-network','apply-network'):
        return 'Declare the inputs, hidden layer and output scale'
    if verb=='add-component':
        return 'Define the structural model'
    if verb in ('add-output','add-input'):
        return 'Declare the model interface'
    if verb=='add-endpoint':
        return 'Define the observation law'
    if verb=='add-mixture':
        return 'Specify the latent classes and clearance in each class'
    if verb=='relate':
        return 'Share parameters across treatment arms'
    if verb=='add-hidden-chain':
        return 'Specify the state transitions and correlations'
    if verb=='add-parameter' and 'residual' in args:
        return 'Declare residual error parameters'
    if verb in ('add-model-event','set-dose-value','set-imputation'):
        return 'Specify how events and inputs enter the model'
    if verb=='check':
        return 'Check compilation'
    if verb=='set-expression':
        return 'Define the individual relationship'
    return 'Declare parameters and variability'


def metadata(slug, children=False):
    lines = []
    for path,labels in LABELS.get(slug,{}).items():
        if children != (path!='model.json'):
            continue
        if not lines:
            lines += ['', '# Match the package metadata reported by the library',
                      "python3 - <<'PY'", 'from pathlib import Path', 'import json']
        lines += [f'path = Path("{path}")', 'package = json.loads(path.read_text())',
                  'package["capability_requirements"] = '+json.dumps(labels)]
        if slug==VIRAL:
            lines += ['# Spell out the empty list of input ports',
                      'package["scientific_model"]["interface"].setdefault("inputs", [])']
        lines += ['path.write_text(json.dumps(package, indent=2) + "\\n")']
    return lines+['PY'] if lines else []


def start(e):
    """Common prefix of the downloadable build and the complete analysis."""
    lines = ['#!/bin/sh','(','set -eu',f'd="$PWD/examples/models/{e["slug"]}"',
             'export PATH="$PWD/target/release:$PATH"', 'out=$(mktemp -d "${TMPDIR:-/tmp}/mantra.XXXXXXXX")',
             'echo "Results in $out"', 'cd "$out"', '', '# Save the edit reports', '{']
    last = None
    for step in e['steps']:
        if step[0]=='compose':
            lines += metadata(e['slug'],children=True)
        heading = phase(step)
        if heading!=last:
            lines += ['', '# '+heading]
            last = heading
        lines.append(command(step))
    lines += ['} > authoring.log'] + metadata(e['slug'])
    return lines+['', '# Compile and compare with the library reference',
                  'mantra model check model.json > rebuilt-check.json',
                  "python3 - "+e['semantic_hash']+" <<'PY'",
                  'import json, sys',
                  'with open("rebuilt-check.json") as report:',
                  '    result = json.load(report)',
                  'if not result["compiles"] or result["semantic_hash"] != sys.argv[1]:',
                  '    raise SystemExit("Rebuilt model differs from the library reference")',
                  'print("Verified", result["semantic_hash"])','PY']


def script(e):
    return '\n'.join(start(e)+[')',''])


def identity(binary,path,cwd):
    check = subprocess.run([binary,'model','check',path],cwd=cwd,check=True,capture_output=True,text=True)
    report = json.loads(check.stdout)
    if not report['compiles']:
        raise ValueError(f'{path} did not compile')
    return {key:report[key] for key in ('semantic_hash','package_hash')}


def check_dsl(binary,source,work,slug,name,expected,record):
    """Execute the published source in isolation. Compare canonical packages as well as model meaning."""
    basename=filename(slug,name)
    here=work/(basename+'.test')
    here.mkdir()
    result=subprocess.run([binary,'dsl','export',source],cwd=here,text=True,capture_output=True,timeout=30)
    refusal=UNAVAILABLE.get((slug,name))
    evidence=dict(input=sha256(source.read_bytes()).hexdigest())
    if refusal:
        if result.returncode!=1 or refusal[0] not in result.stderr:
            raise ValueError(f'Revisit the export limitation for {basename}')
        return dict(evidence,reason=refusal[1])
    if result.returncode:
        raise ValueError(f'{basename} export failed. Review the diagnostic before recording a limitation. {result.stderr}')
    text=result.stdout
    if record is not None:
        if text!=record['text']:
            raise ValueError(f'{basename} differs from the installed exporter')
        text=record['text']
    (here/basename).write_text(text)
    def run(*args):
        return subprocess.run([binary,'dsl',*args],cwd=here,text=True,capture_output=True,
                              check=True,timeout=30).stdout
    check=json.loads(run('check',basename,'--format','json'))
    assert check['status']=='compiles' and check['canonical_digest']==expected['package_hash'],basename
    assert check['semantic_hash']==expected['semantic_hash'],basename
    run('build',basename,'-o','rebuilt.json')
    if identity(binary,here/'rebuilt.json',here)!=expected:
        raise ValueError(f'{basename} builds a different package')
    evidence.update(expected,file=basename,text=text,sha256=sha256(text.encode()).hexdigest())
    if record is not None and evidence!=record:
        raise ValueError(f'Refresh the evidence for {basename}')
    return evidence


def verify_one(e,source,binary,refresh):
    """Expose only non-package inputs to the listing, then independently compile both packages."""
    slug = e['slug']
    directory = source/'examples/models'/slug
    with tempfile.TemporaryDirectory(prefix='book-build-') as tmp:
        work = Path(tmp)
        inputs = work/'examples/models'/slug
        inputs.mkdir(parents=True)
        for name in INPUTS.get(slug,()):
            shutil.copyfile(directory/name,inputs/name)
        bin_dir = work/'target/release'
        bin_dir.mkdir(parents=True)
        (bin_dir/'mantra').symlink_to(binary)
        result = subprocess.run(['sh'],cwd=work,env=dict(os.environ,TMPDIR=tmp),
                                text=True,input=script(e),capture_output=True,timeout=120)
        if result.returncode:
            raise ValueError(f'{slug} failed to build: {result.stderr[-1200:]}')
        built, = work.glob('*/rebuilt-check.json')
        if refresh:
            e['dsl']={}
        for name in ('model.json',*EXTRA.get(slug,())):
            original = identity(binary,directory/name,work)
            rebuilt = identity(binary,built.parent/name,work)
            if original!=rebuilt or (name=='model.json' and original['semantic_hash']!=e['semantic_hash']):
                raise ValueError(f'{slug}/{name} differs: {original} vs {rebuilt}')
            expected = json.loads((directory/name).read_text())
            actual = json.loads((built.parent/name).read_text())
            if actual!=expected:
                fields = [k for k in actual.keys()|expected.keys() if actual.get(k)!=expected.get(k)]
                raise ValueError(f'{slug}/{name} package differs in {fields}')
            e['dsl'][name]=check_dsl(binary,directory/name,work,slug,name,original,
                                     None if refresh else e['dsl'][name])


def verify(models,source,refresh=False):
    from catalog import local_binary
    binary = local_binary(source)
    if not binary:
        raise SystemExit('Build mantra or set MANTRA_BIN to check the example reconstructions.')
    for e in models.values():
        verify_one(e,source.resolve(),Path(binary).resolve(),refresh)
    total=sum(len(e['dsl']) for e in models.values())
    refused=sum('reason' in r for e in models.values() for r in e['dsl'].values())
    print(f'{total-refused} DSL packages matched JSON and CLI. {refused} documented refusals.')
    print(f'Compiled and matched {len(models)} example models and '
          f'{sum(len(EXTRA.get(s,())) for s in models)} related packages.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    args = parser.parse_args()
    import model_library
    verify(model_library.load(args.source)['entries'],args.source)
