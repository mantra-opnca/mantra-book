"""Project the MANTRA examples into a portable book index and executable recipes."""
import argparse
import construction
import model_views
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT/'reference/model-library.json'
ART = ROOT/'reference/model-library'
KEY = 'model-library'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def output(step):
    return step['name'] + ('.svg' if 'figure' in step else '.json')


def safe_name(name):
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]*', name):
        raise ValueError(name)
    return name


def recipe(entry):
    """Run from a checkout in a subshell. Keep inputs and perturbed starts apart."""
    slug = safe_name(entry['slug'])
    lines = construction.start(entry)+['', '# Validate the event data',
                                       'mantra validate-data "$d/events.json" > validation.json']
    comparisons = []
    values = {'dir': '$d', 'events': '$d/events.json', 'tmp': '.'}
    for w in entry['workflows']:
        name = safe_name(w['name'])
        lines += ['', '# '+name]
        values['model'] = 'model.json'
        if w.get('start'):
            values['model'] = name+'.model.json'
            lines.append(f'cp model.json {name}.model.json')
            for param, x in w['start'].items():
                lines.append(f'mantra model set-parameter {name}.model.json {shlex.quote(param)} --value={float(x)!r}')
        values['out'] = output(w)

        def arg(s):
            if not re.fullmatch(r'[A-Za-z0-9_.=/{}:%*-]+', s) or '..' in s:
                raise ValueError(s)
            for local in construction.EXTRA.get(slug,()):
                s = s.replace('{dir}/'+local,local)
            s = re.sub(r'\{([^{}]+)\}', lambda m: values[m[1]], s)
            return '"'+s+'"' if '$d' in s else shlex.quote(s)

        command = 'mantra '+' '.join(map(arg, w['args']))
        if 'expect_exit' in w:
            lines += ['status=0', f'{command} 2> {name}.log || status=$?',
                      f'test "$status" -eq {int(w["expect_exit"])}',
                      f'grep -F -- {shlex.quote(w["expect_stderr"])} {name}.log']
            continue
        if '{out}' not in w['args']:
            command += ' > '+output(w)
        lines.append(command)
        values[name+'.out'] = output(w)
        if 'figure' in w:
            comparisons.append(f'cmp {output(w)} "$d/{w["figure"]}"')
    if comparisons:
        lines += ['', '# Compare all drawings after rendering', 'different=0']
        lines += [cmd+' || different=1' for cmd in comparisons]
        lines += ['test "$different" -eq 0']
    return '\n'.join([*lines, ')', ''])


def replay(source, slug, entry):
    """Independently run the published shell listing and compare all recorded results."""
    sys.path.insert(0, str(source/'examples/tools'))
    import examples as harness
    directory = source/'examples/models'/slug
    meta = tomllib.loads((directory/'example.toml').read_text())
    with tempfile.TemporaryDirectory() as scratch:
        env = dict(os.environ, TMPDIR=scratch)
        binary = os.environ.get("MANTRA_BIN","mantra")
        harness.check_documents(binary, directory, meta, harness.schema_index())
        harness.check_data(binary, directory, meta, Path(scratch))
        run = subprocess.run(['sh'], cwd=source, env=env, text=True, input=recipe(entry))
        if run.returncode:
            raise ValueError(f'{slug} recipe or drawing comparison failed. Check against the MANTRA harness.')
        work, = [p for p in Path(scratch).iterdir() if (p/'model-check.json').is_file()]
        for w in meta['workflows']:
            if 'figure' in w or 'expect_exit' in w:
                continue
            report = json.loads((work/output(w)).read_text())
            actual = json.loads(json.dumps(harness.summarize(w, report)))
            expected = json.loads((directory/'expected'/(w['name']+'.json')).read_text())
            errors = harness.compare(expected, actual, w['rtol'], w['atol'])
            if errors:
                raise ValueError((slug, w['name'], errors[:3]))
            if w['name']=='model-check':
                assert json.loads((work/'rebuilt-check.json').read_text())['semantic_hash']==expected['semantic_hash']
    print('Reproduced', slug, flush=True)



def svg_info(path):
    # Serve only static native drawings, including when opened in a separate tab.
    data = path.read_bytes()
    assert b'<!' not in data.replace(b'<![CDATA[', b'') and b'<?xml-stylesheet' not in data
    root = ET.fromstring(data)
    ns = '{http://www.w3.org/2000/svg}'
    for node in root.iter():
        assert node.tag in {ns+t for t in 'svg defs g rect path text title desc clipPath metadata'.split()}
        for key, value in node.attrib.items():
            assert not key.lower().startswith('on') and 'href' not in key and key!='style'
            assert 'url(' not in value.lower() or re.fullmatch(r'url\(#[\w-]+\)', value)
    return dict(sha256=digest(path), title=root.findtext(ns+'title'), alt=root.findtext(ns+'desc'))


def finding(report):
    """Count pointwise comparisons only, never turn a panel into a pass/fail test."""
    if 'exploration.denominators.successful' in report:
        return dict(profile_points=report['exploration.denominators.successful'])
    if 'fitted.band.method' in report:
        return dict(band=report['fitted.band.method'])
    if 'metrics' in report:
        return dict(metrics={m['metric']:m['statuses'] for m in report['metrics']})
    result = dict(replicates=report['replicates'])
    if 'survival-vpc' in report['schema_version']:
        return dict(**result, survival=[{k:s[k] for k in ('name','subjects','censored','simulated_absent')}
                                       for s in report['strata']])
    counts = Counter()
    for stratum in report['strata']:
        for b in stratum['bins']:
            if 'proportions' in b:
                label = 'observed proportions'
                pairs = [(p['observed'],p) for p in b['proportions']]
            elif 'shares' in b:
                label = 'decoded state shares'
                pairs = [(p['decoded'],p) for p in b['shares']]
            else:
                label = 'observed percentiles'
                obs = {p['probability']:p.get('value') for p in b['observed']}
                assert set(obs)=={p['probability'] for p in b['simulated']}
                pairs = [(obs[p['probability']],p) for p in b['simulated']]
            for value, interval in pairs:
                counts['total'] += 1
                if None in (value,interval.get('lower'),interval.get('upper')):
                    counts['undefined'] += 1
                elif not interval['lower'] <= value <= interval['upper']:
                    counts['outside'] += 1
    return dict(**result, label=label, counts=counts,
                failures=[n for n in report.get('notes',[]) if 'simulations failed' in n or 'values are absent' in n])


def project(source, refresh=False):
    models = source/'examples/models'
    catalog = tomllib.loads((models/'catalog.toml').read_text())
    assert catalog['schema']=='mantra.example-catalog/v1'
    sections = catalog['section']
    slugs = [slug for section in sections for slug in section['examples']]
    assert len(slugs)==len(set(slugs)) and set(slugs)=={p.name for p in models.iterdir() if p.is_dir()}
    entries = {}
    if refresh:
        ART.mkdir(exist_ok=True)
        for name in ('LICENSE','NOTICE'):
            (ART/(name+'.txt')).write_text((source/name).read_text().rstrip()+'\n')
    for section in sections:
        for slug in section['examples']:
            directory = models/safe_name(slug)
            m = tomllib.loads((directory/'example.toml').read_text())
            assert m['schema']=='mantra.example/v1' and m['slug']==slug and m['section']==section['id']
            assert m['maturity']=='runnable' and m['data']['kind']=='synthetic', slug
            assert m['data']['generator'] in ('simulate','script','none')
            assert m['data']['license']=='Same terms as the repository (see LICENSE)'
            assert (m['model'],m['events'])==('model.json','events.json')
            assert m.get('authoring',{}).get('script') in (None,'build.sh')
            assert m['provenance'] in ('adapted','inspired') and m['references']
            def read(name):
                return json.loads((directory/name).read_text())

            model = read('model.json')['scientific_model']
            records = read('events.json')['records']
            e = {k:m[k] for k in ('slug','title','section','tags','capabilities','provenance',
                                  'references','data','validation_evidence','extra_files')}
            if slug=='neural-covariate-effect':
                observations = [r for r in records if r['kind']=='observation']
                assert Counter(Counter(r['subject'] for r in observations).values())=={7:24}
                assert {r['time'] for r in observations}=={.5,1,2,4,8,12,24}
                e['data']['description'] = 'Supplied neural covariate fixture with seven observations per subject.'
            e.update(effects=[dict(block=b['id'],names=b['effects'],covariance=b['covariance'],
                                   level=next(iter(b.get('level',{})),'subject'))
                              for b in model['random_effects']],
                     authoring=m.get('authoring'), subjects=len({r['subject'] for r in records}),
                     records=Counter(r['kind'] for r in records),
                     components={c['id']:c['kind'] for c in model['components']},
                     endpoints={ep['id']:[ep['likelihood'].get('family',ep['likelihood']['kind']),
                                          ep.get('unit',{}).get('symbol')] for ep in model['endpoints']},
                     parameter_order=[p['id'] for p in model['parameters']],
                     parameters={p['id']:[p['value'],p['unit']['symbol']] for p in model['parameters']},
                     workflows=[])
            for relation in model.get('parameter_relations',[]):
                assert relation['kind']=='same',slug
                e.setdefault('ties',{}).update(zip(relation['dependent'],relation['source'],strict=True))
            if model.get('population_mixture'):
                mixture = model['population_mixture']
                assert mixture['weights']['kind']=='fit'
                e['weights'] = dict(zip((c['id'] for c in mixture['classes']),mixture['weights']['initial'],strict=True))
            paths = [p for p in sorted(directory.rglob('*')) if p.is_file() and p.name!='.DS_Store'
                     and '__pycache__' not in p.parts]
            e['inputs'] = {p.relative_to(directory).as_posix():digest(p) for p in paths}
            expected, figures = {}, set()
            for workflow in m['workflows']:
                w = {k:v for k,v in workflow.items() if k not in ('summary','description','timeout')}
                # The release harness uses these selectors instead of the standard
                # fit summary for mixture weights, generated events and other custom results.
                if w['args'][0]=='fit' and 'summary' in workflow:
                    w['summary']=workflow['summary']
                name = safe_name(w['name'])
                e['workflows'].append(w)
                if 'expect_exit' in w:
                    assert w['expect_exit']>0 and w['expect_stderr']
                elif 'figure' in w:
                    assert re.fullmatch(r'figures/[\w-]+\.svg',w['figure'])
                    path = directory/w['figure']
                    figures.add(path)
                    spec = next(s for s in e['workflows'] if '{'+s['name']+'.out}'==w['args'][2])
                    report = expected[spec['args'][2][1:-5]]
                    w['image'] = dict(**svg_info(path), **finding(report))
                    if refresh:
                        shutil.copyfile(path, ART/(slug+'--'+output(w)))
                else:
                    expected[name] = report = read('expected/'+name+'.json')
                    if name=='model-check':
                        assert report['compiles']
                        e['semantic_hash'] = report['semantic_hash']
                    if w['args'][0]=='fit' or w['args'][:2]==['qsp','fit']:
                        w['result'] = report
                        args = w['args']
                        if '--held-request' in args or args[:2]==['qsp','fit']:
                            ref = args[args.index('--held-request')+1] if '--held-request' in args else args[5]
                            assert ref.startswith('{dir}/') and ref[6:] in e['inputs'],ref
                            request = read(ref[6:])
                            held = request.get('held') if args[0]=='qsp' else request
                            if held:
                                assert held['schema_version']=='mantra.held-parameter-request/v1alpha1'
                                assert all(x['kind'] in ('parameter','random_effect_group') for x in held['held'])
                                w['held'] = held['held']
            assert set(directory.glob('figures/*'))==figures
            assert set(directory.glob('expected/*.json'))=={directory/'expected'/(k+'.json') for k in expected}
            assert len(e['workflows'])==len({w['name'] for w in e['workflows']})
            entries[slug] = e
    deps = ['validation/scripts/neural_network_examples.py','validation/qsp_calibration/generate_demonstrator.py',
            'fixtures/one_compartment_oral.model.json','validation/global_start/fixtures/tcl_viral_censored.model.json',
            'examples/models/catalog.toml','examples/tools/examples.py','examples/README.md','LICENSE','NOTICE']
    return dict(sections=sections, entries=entries, sources={p:digest(source/p) for p in deps})


def load(source=None):
    data = json.loads(SNAPSHOT.read_text())
    if source:
        live = project(source)
        if live!=data:
            changed = [s for s in set(live['entries'])|set(data['entries'])
                       if live['entries'].get(s)!=data['entries'].get(s)]
            raise SystemExit('MANTRA example library changed. Review and refresh the index. '+', '.join(sorted(changed)))
    for name in ('LICENSE','NOTICE'):
        assert (ART/(name+'.txt')).is_file(), name
        if source:
            assert (source/name).read_text().strip()==(ART/(name+'.txt')).read_text().strip()
    from atlas import COMMAND, CMD
    images = set()
    slugs = [s for section in data['sections'] for s in section['examples']]
    assert len(slugs)==len(set(slugs)) and set(slugs)==set(data['entries'])
    construction.attach(data['entries'])
    model_views.attach(data['entries'],source)
    for slug,e in data['entries'].items():
        assert slug==e['slug'] and e['semantic_hash'] and e['references']
        assert all(s not in json.dumps(e) for s in ('/Users/', '/private/tmp/', 'file://'))
        recipe(e)
        assert set(e["build_commands"])<=set(CMD), slug
        for w in e['workflows']:
            assert COMMAND.match(' '.join(w['args'])), w['args']
            if 'figure' in w:
                path = ART/(slug+'--'+output(w))
                images.add(path)
                for k,v in svg_info(path).items():
                    assert w['image'][k]==v, path
                assert e['inputs'][w['figure']]==w['image']['sha256']
    assert images==set(ART.glob('*.svg')), 'Missing or obsolete library drawings'
    return data


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--replay', action='store_true')
    parser.add_argument('models', nargs='*', help='Limit replay to these directory names')
    args = parser.parse_args()
    if args.refresh or args.replay:
        assert args.source
    if args.refresh:
        updated = project(args.source,True)
        serialized = json.dumps(updated, indent=2, ensure_ascii=False)+'\n'
        construction.refresh(updated['entries'],args.source)
        model_views.collect(args.source,updated['entries'],True)
        SNAPSHOT.write_text(serialized)
    data = load(args.source)
    if args.replay:
        selected = args.models or data['entries']
        if set(selected)-set(data['entries']):
            parser.error('Unknown model name')
        failed = []
        for name in selected:
            try:
                replay(args.source.resolve(), name, data['entries'][name])
            except (subprocess.CalledProcessError, ValueError) as exc:
                print(name, exc, file=sys.stderr)
                failed.append(name)
        if failed:
            raise SystemExit('Check these examples: '+', '.join(failed))
    elif args.models:
        parser.error('Model names require --replay')
    print(len(data['entries']), 'models checked')
