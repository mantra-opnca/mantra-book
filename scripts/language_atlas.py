"""Build the HTML and printed language index from the same reviewed reader vocabulary."""
from hashlib import sha256
from html import escape
from pathlib import Path
import json
import os
import sys
import re
import subprocess
import tempfile
import textwrap
import language_events
import language_contract

ROOT = Path(__file__).resolve().parents[1]
KEY = 'language-atlas'
BOOK = 'https://book.mantra.tools/'
TITLE = 'Model language atlas'
MARKER = '<!-- LANGUAGE INDEX -->'
SNAPSHOT = ROOT/'reference/language.md'
EXAMPLE = ROOT/'examples/translation'
GROUPS = {'Compositions':'Compositions','Extensions that come with MANTRA':'Language extensions',
          'Sections':'Model declarations','Components':'Structural components',
          'Likelihoods':'Observation laws','Beside the model':'Requests and builds',
          'Phrases inside a row':'Phrases','Diagnostic codes':'Diagnostics'}
DEST = {'held':'held-parameter-request','prior':'population-prior','expand':'model-source'}
DSL = dict(fit='settings',restore='build',expand='extensions',extensions='extensions',lock='local-modules',
           check='diagnostics', builds='build', build='build', fmt='reading',
           export='translation', reference='search')


def table(kind):
    return [line.split('\t') for line in (ROOT/f'reference/language-{kind}.tsv').read_text().splitlines()
            if line and not line.startswith('#')]


def source_key(line):
    """Heading and selector links in the library retain the exact text for copy."""
    line = line.strip()
    for spelling,key in SPELLINGS:
        if line==spelling or line.startswith(spelling+' '):
            return key
    if line.startswith('Likelihood = ') and '(' in line:
        return 'family'
    if line.startswith('Type = '):
        return 'component'
    return None


def spellings():
    pairs=[]
    for key,label,*_ in table('basics')+table('topics'):
        if key in ('roles','same','family','law','anchor','action'):
            continue
        pairs.append((label.split(' NAME')[0].split(' [NAME]')[0],key))
    pairs.extend((name,'roles') for name in next(r for r in table('basics') if r[0]=='roles')[-1].split(';'))
    return sorted(pairs,key=lambda pair:-len(pair[0]))


SPELLINGS = spellings()


ATLAS = EXAMPLE/'atlas'
VALUES = ROOT/'reference/language-values.txt'
RULES = ROOT/'reference/language-rules.json'
EXTRA = {
    'event':('series','event'),
    'same':('iov-lumped','subject'), 'variability':('inferred','variability'),
    'prior':('requests','prior'), 'held':('requests','held'), 'build':('requests','build'),
    'add-iov':('recipes','add-iov'), 'create-network':('recipes','create-network'),
    'construct-frem':('recipes','construct-frem'), 'expand':('volume','expand'),
    'anchor':('processed','processed'), 'tte':('recurrent','tte'),
}
LABELS = {'scale-law':'Shrinkage scale law','same':'Same as', 'observe':'Observe', 'anchor':'Time anchors',
          'action':'Event actions', 'law':'Emission laws', 'family':'Likelihood family calls'}


# Entries that quote a surrounding declaration link to the guide for the shared rows.
RELATED = {
    'same': ['subject'], 'variability': ['subject'], 'lumped': ['same'],
    'event': ['action','anchor','register'], 'action': ['event'], 'register': ['event'],
    'anchor': ['processed','event'], 'observe': ['proportional','family'],
    'member': ['chain','law'], 'hmm': ['law'], 'law': ['hmm'],
    'relation': ['same'], 'model': ['linear'], 'component': ['linear','zero'],
    'build': ['held','prior','add-iov','create-network','expand','construct-frem'], 'add-iov': ['lumped'], 'create-network': ['network'],
    'construct-frem': ['frem'],
}


def related(key,row):
    ids=list(RELATED.get(key,[]))
    if row['group']=='Observation laws' or key=='family':
        ids.append('observe')
    if row['group']=='Structural components' and key!='odes':
        ids.append('component')
    return ids


def related_links(index,key):
    result=[('lang-'+other,index[other]['label']) for other in related(key,index[key])]
    if key in ('event','action','register'):
        result.insert(0,('sec-event-schedule','Compare the three dose schedules'))
    destinations={
        'model': ('sec-requires','Compare three capability lists'),
        'build': ('sec-language-requests','All six selections with examples'),
        'held': ('sec-build-inheritance','Inherit or replace a hold'),
        'prior': ('sec-build-choices','Exchange prior requests'),
        'add-iov': ('sec-build-recipes','Compare occasion recipes'),
        'create-network': ('sec-build-recipes','Compare network recipes'),
        'construct-frem': ('sec-build-frem','Combine generated and named holds'),
        'expand': ('sec-atlas-lua','Compare two Lua calls')}
    destinations['relation']=('sec-language-relations','Compare all six kinds')
    if key in ('model','build','held','prior','parameters','individual','component','observe'):
        result.insert(0,('sec-language-names','Names and quotation marks'))
    if key in destinations:
        result.insert(0,destinations[key])
    return result


def example_fields(sample):
    """Literal field names, excluding user-named rows, continuations and nested tables."""
    section=None
    for line in sample.splitlines():
        if line and not line[0].isspace():
            section=source_key(line)
        if section in ('parameters','residual','roles','individual','inputs','outputs','metadata'):
            continue
        match=re.match(r'^    (\S.*?)\s+=\s+',line)
        if not match:
            continue
        name=match[1]
        if section=='covariates':
            yield 'imputation'
        elif section=='odes' and name.startswith('d('):
            yield 'rate equation'
        elif name.startswith('Same as '):
            yield 'Same as'
        elif name.split()[0] in ('Group','Model','Hash','variance','covariance','factor','correlation','sd','Class',
                                   'Sensor','Input','Output','Covariate','Substance','Initial',
                                   'Term','After','Replace') and name not in ('Sensor output','Sensor selector'):
            yield name.split()[0]
        else:
            yield name


def check_explanations(index):
    for key,row in index.items():
        if not row['samples']:
            continue
        guides=[row]+[index[n] for n in related(key,row)]
        text=' '.join(name+' '+detail for r in guides for name,detail in r['guide']).casefold()
        for _,sample,_ in row['samples']:
            for field in example_fields(sample):
                assert re.search(r'\b'+re.escape(field.casefold())+r'\b',text),(
                    f'Explain {field} in {key} or link the shared declaration that explains it')
    # The repeat and state-read clauses belong to Then, never at rule level.
    headings=[name.split(' · ')[0] for name,_ in index['event']['guide']]
    assert set(headings)=={'When','If','Then','Priority','Lifecycle','Package fields'}
    assert any(n.startswith('Then ·') and 'times every' in t for n,t in index['event']['guide'])


def guidance():
    """Keep the choices next to the field. Reuse fields with identical semantics."""
    sections={}
    for line in VALUES.read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        if line.startswith('@'):
            name=line[1:]
            assert name not in sections, name
            sections[name]=[]
        else:
            sections[name].append(line)
    result={}
    for key,lines in sections.items():
        if key.startswith('+'):
            continue
        rows=[]
        for item in lines:
            for line in sections[item] if item.startswith('+') else [item]:
                field,description=line.split(' | ')
                assert field and description and description.count('`')%2==0, line
                rows.append((field,description))
        assert rows, key
        result[key]=rows
    settings=SNAPSHOT.read_text().split('### `Fit settings [NAME]`')[1].split('\n### ')[0]
    for line in settings.splitlines():
        if line.startswith('| `'):
            if line.startswith('| `--'):
                flag,why=(item.strip() for item in line.strip('|').split('|'))
                why=why.replace("one run's own files","files for one run").replace("its bundle","the bundle").replace("its records","the records")
                result['settings'].append((flag.strip('`'),'Outside Fit settings. '+why[0].upper()+why[1:]+'.'))
                continue
            assert line.count('|')==5, line
            row,value,default,flag=(item.strip() for item in line.strip('|').split('|'))
            assert flag.startswith('`--'), line
            fallback=' Default '+default+'.' if default else ' The default depends on the analysis or the setting is optional.'
            result['settings'].append((row.strip('`'),value.replace('A, B','2, 1')+'.'+fallback+' Fit flag '+flag+'.'))
    return result


def excerpt(path,key):
    source=path.read_text()
    blocks=re.split(r'\n(?=[^\s])',source)
    matches=[b.strip() for b in blocks if any(source_key(line)==key for line in b.splitlines())]
    assert matches,(path,key)
    if key=='build':
        return '\n\n'.join(matches)
    if key=='units':
        return matches[0].split('    Description =')[0].rstrip()
    if key=='aggregate':
        return matches[0].split('    Term reported_quartiles')[0].rstrip()
    return matches[0]


BUNDLED=ROOT/'examples/language/bundled'
MODULES={
    'transit-module':[('Under Differential equations','    Transit ')],
    'hmm-module':[('First observation','Observe FEV1 '),('Second observation','Observe PRO ')],
    'irt-module':[('Binary items','Three parameter logistic items'),('Ordered items','Ordered logistic items')],
}


def module_id(key):
    return 'mantra.'+key.removesuffix('-module')


def module_report(key):
    return json.loads((BUNDLED/(module_id(key)+'.json')).read_text())


def module_links(key):
    module=module_id(key)
    return [('Model document','library/modules/'+module_report(key)['document']['path']),
            ('Expanded document','extensions/'+module+'.expanded.mantra'),
            ('Call report','extensions/'+module+'.json'),
            ('Lua source','extensions/'+module+'.lua')]


def examples(key,library):
    folder=ROOT/'examples/language'
    if key in ('settings','data','composition','exposure','scale-law'):
        path={'composition':ROOT/'examples/library/studies/pkpd-composition/study.mantra',
              'exposure':folder/'exposure/auc.mantra','scale-law':folder/'shrinkage.mantra'}.get(key,folder/'study.mantra')
        text=path.read_text()
        if key=='scale-law':
            text=text[text.index('Population prior shrinkage'):]
        elif key=='exposure':
            text=text[text.index('Exposure AUC24'):]
        elif key=='composition':
            text=text.split('\nData cohort')[0]
        elif key=='data':
            text=text[text.index('Data\n'):].split('\nFit settings')[0]
        elif key=='settings':
            text=text[text.index('Fit settings\n'):].split('\nBuild fixed')[0]
        return [('Study document',text.strip(),file_url(path))]
    if key in MODULES:
        path=folder/'modules'/module_report(key)['document']['path']
        text=path.read_text()
        result=[]
        for title,heading in MODULES[key]:
            start=text.index(heading)
            end='\nObserve ' if key=='hmm-module' else '\n\n'
            result.append((title,text[start:].split(end,1)[0].rstrip(),file_url(path)))
        return result
    pieces=[]
    if library!='-' and key not in ('add-iov','create-network','construct-frem'):
        path=ROOT/'examples/library/dsl'/(library+'.mantra')
        part={'law':'hmm','action':'event'}.get(key,key)
        block=excerpt(path,part)
        if key=='law':
            block='    Emissions'+block.split('    Emissions',1)[1]
        title='One dose after the first crossing' if key=='event' else 'Example'
        pieces.append((title,block,'model-library.html#dsl-'+library))
    if not pieces or key in EXTRA:
        name,part=EXTRA.get(key,(key,key))
        path=({'zero':ROOT/'examples/language/zero.mantra','iov-lumped':ROOT/'examples/library/dsl/iov-lumped.mantra',
               'volume':ROOT/'examples/language/volume.mantra'}).get(name,ATLAS/(name+'.mantra'))
        title={'event':'Three doses at fixed intervals after the first crossing',
               'variability':'Inferred occasions','tte':'Recurrent events',
               'aggregate':'First term of the observation model'}.get(key,'Example')
        pieces.append((title,excerpt(path,part),file_url(path)))
    if key=='relation':
        for kind,title in [('factor','Two pairs with one multiplier'),('gt','A positive gap'),('sd','Scaling an effect SD')]:
            path=ROOT/f'examples/language/relations/{kind}.mantra'
            pieces.append((title,excerpt(path,key),file_url(path)))
    if key=='model':
        pieces[0]=('Derived list',*pieces[0][1:])
        for title,path in [('Empty list',ROOT/'examples/language/oral.mantra'),
                           ('Explicit list',ROOT/'examples/language/extensions.mantra')]:
            pieces.append((title,excerpt(path,key),file_url(path)))
    if key=='build':
        path=ROOT/'examples/language/choices.mantra'
        pieces=[('Exchanging holds and priors',excerpt(path,key),file_url(path))]
    if key in ('held','prior'):
        title='One parameter on the natural scale' if key=='prior' else 'A different model spells the absorption rate KA'
        path=ROOT/'examples/language/oral.mantra'
        pieces.append((title,excerpt(path,key),file_url(path)))
    return pieces


def file_url(path):
    return 'https://github.com/mantra-opnca/mantra-book/blob/main/'+path.relative_to(ROOT).as_posix()


def verify_examples(binary,source):
    """Compile complete sources. A successful parse alone does not check requests."""
    def cli(*args,status=0):
        result=subprocess.run([binary,'dsl',*args],text=True,capture_output=True)
        assert result.returncode==status,(args,result.stdout,result.stderr)
        return result.stdout
    with tempfile.TemporaryDirectory() as directory:
        out=Path(directory)
        for doc in sorted(ATLAS.glob('*.mantra')):
            header,body=doc.read_text().split('\n',1)
            if source and header.startswith('# MANTRA source '):
                fixture=Path(source)/header.split(' ',3)[3]
                assert cli('export',fixture).rstrip()==body.rstrip(),f'Review {doc.name} against {fixture}'
            cli('check',doc,'--format','json')
        for name,build in [('requests','constrained'),('requests','informed'),
                           ('recipes','iov'),('recipes','learned'),('recipes','frem')]:
            if build=='frem' and not source:
                continue
            extra=['--events',Path(source)/'examples/models/frem-covariates/events.json'] if build=='frem' else []
            cli('build',ATLAS/(name+'.mantra'),'--build',build,'--out-dir',out/build,*extra)
        renal=(ROOT/'examples/library/dsl/time-varying-renal-function.mantra').read_text()
        alternative=out/'renal.mantra'
        for form in ('step backward','smooth(curve = linear)','smooth(curve = log)'):
            assert 'step forward' in renal and form in VALUES.read_text()
            alternative.write_text(renal.replace('step forward',form))
            cli('check',alternative)
        text=(ATLAS/'requests.mantra').read_text()
        probe=out/'probe.mantra'
        opening=text.split('Held parameters fixed',1)[1].split('Population prior joint',1)[0]
        assert 'Held parameters fixed'+opening.rstrip() in (ROOT/'chapters/language-atlas.qmd').read_text()
        renamed=text.replace('Ka','absorptionRate')
        probe.write_text(renamed)
        cli('check',probe)
        probe.write_text(renamed.replace('Parameter = CL, V, absorptionRate','Parameter = CL, V, absorptionrate'))
        report=json.loads(cli('check',probe,'--format','json',status=1))
        assert 'held' in {d['code'] for d in report['diagnostics']}
        # A covariance takes exactly two effects even though the reader prints a list.
        for pair in ['ETA_CL','ETA_CL, ETA_V, ETA_KA']:
            probe.write_text(text.replace('Covariance = ETA_CL, ETA_V','Covariance = '+pair))
            report=json.loads(cli('check',probe,'--format','json',status=1))
            assert 'covariance' in {d['code'] for d in report['diagnostics']}
        probe.write_text(text.replace('Parameter = CL, V, Ka','Parameter = Ka'))
        cli('check',probe)
        recipe=(ATLAS/'recipes.mantra').read_text()
        probe.write_text(recipe.replace('Max occasions = 3','Max occasions = 3\n    Occasion effects = first, second'))
        report=json.loads(cli('check',probe,'--format','json',status=1))
        assert 'missing_field' in {d['code'] for d in report['diagnostics']}

        # Check where the reader ends and the compiler enforces additional constraints.
        for doc,old,new,code,detail in [
            ('series','Lifecycle = once','Repeat = 3','unknown_field','Repeat'),
            ('series','Lifecycle = once','Lifecycle = repeating','unknown_word','per anchor'),
            ('series','3 times','0 times','compiler','repeat.count'),
            ('series','3 times','10001 times','compiler','10000'),
            ('series','every 8','every 0','compiler','repeat.interval'),
            ('series','Lifecycle = once','If = assessed(DV) > 4.25\n    Lifecycle = once',
             'compiler','guarded threshold'),
            ('series',language_events.CLAUSE,', state read at trigger','compiler','state_read'),
            ('condition','    Trigger =','    Lifecycle = once\n    Trigger =','compiler','lifecycle'),
            ('spatial','planar','cylindrical','compiler','cylindrical'),
            ('spatial','planar','spherical','compiler','spherical'),
            ('spatial','length 1','moving length 1','compiler','moving domain'),
            ('spatial','32 uniform cells','faces at 0, 0.3, 1','compiler','uniform'),
            ('spatial','32 uniform cells','1 uniform cells','compiler','2 and 512'),
            ('spatial','32 uniform cells','513 uniform cells','compiler','2 and 512'),
            ('spatial','at 0.4','at record value pos','compiler','record')]:
            original=(ATLAS/(doc+'.mantra')).read_text()
            assert original.count(old)==1,(doc,old)
            probe.write_text(original.replace(old,new))
            report=json.loads(cli('check',probe,'--format','json',status=1))
            assert any(d['code']==code and detail in d['message']
                       for d in report['diagnostics']),(new,report['diagnostics'])


def rule_hash(label,forms):
    return sha256('\n'.join([label,*forms]).encode()).hexdigest()


def entries():
    raw = SNAPSHOT.read_text()
    hashes = json.loads((ROOT/'reference/guides.json').read_text())
    assert sha256(raw.encode()).hexdigest()==hashes['model-text-reference.md'], 'Refresh language reference'
    topics = {label:(key,field,meaning,example) for key,label,field,meaning,example in table('topics')}
    assert len(topics)==len(table('topics'))
    rows=[]
    for key,label,field,meaning,example,forms in table('basics'):
        group = ('Observation laws' if label.startswith('Likelihood = ') else
                 'Structural components' if label.startswith('Type = ') else 'Writing a model')
        rows.append((group,key,label,field,meaning,example,forms.split(';')))
    for section in re.split('^## ',raw,flags=re.M)[1:]:
        heading,body=section.split('\n',1)
        group=GROUPS[heading]
        for block in re.split('^### ',body,flags=re.M)[1:]:
            label,template=block.split('\n',1)
            label=label.replace(chr(96),'')
            key,field,meaning,example=topics.pop(label)
            if key=='settings' or key.endswith('-module'):
                source=template.strip()
            else:
                source,=re.findall(r'^```text\n(.*?)^\x60{3}',template,re.S|re.M)
            rows.append((group,key,label,field,meaning,example,source.rstrip().splitlines()))
    assert not topics, topics
    diagnostics=table('diagnostics')
    codes=re.findall(r'^\| `([^\x60]+)` \|',raw.split("## Diagnostic codes\n")[1].split("\n## ")[0],re.M)
    assert [r[0] for r in diagnostics]==codes+['unread_CLASS'], 'Review changed diagnostic codes'
    for code,meaning in diagnostics:
        rows.append(('Diagnostics','diagnostic-'+code,code,'',meaning,'-',[]))
    index={}
    notes=language_contract.guides(guidance())
    rules={}
    order=['Writing a model',*GROUPS.values()]
    rows.sort(key=lambda row:order.index(row[0]))
    library=json.loads((ROOT/'reference/construction.json').read_text())
    for group,key,label,field,meaning,example,forms in rows:
        assert key not in index
        if example!='-':
            assert any(r.get('file')==example+'.mantra' for r in library[example]['dsl'].values())
        path=field
        if field and field!='extensions' and not field.endswith('.json') and not field.startswith('scientific_model.'):
            path='scientific_model.'+field
        samples=[]
        guide=[]
        if group!='Diagnostics':
            rules[key]=rule_hash(label,forms)
            guide=notes.pop(key)
            samples=examples(key,example)
            label=LABELS.get(key,label.removesuffix(' [NAME]').removesuffix(' NAME'))
        visible=' '.join([label,meaning,*(text for _,text in guide)])
        assert not re.search(r'\b(NAME|EXPRESSION|VALUE|ANCHOR|ACTION|FAMILY|LAW|LOGIT)\b|A, B',visible),key
        index[key]=dict(group=group,key=key,label=label,field=path,meaning=meaning,
                        example=example,guide=guide,samples=samples)
    assert not notes, notes
    check_explanations(index)
    language_contract.coverage(index)
    reviewed=json.loads(RULES.read_text())
    changes={k:d for k,d in rules.items() if reviewed.get(k)!=d}
    assert not changes and rules.keys()==reviewed.keys(), (
        'Review changed forms in language-values.txt and their examples before updating '
        'language-rules.json',changes,reviewed.keys()-rules.keys())
    return index


def verify(binary=None,source_root=None):
    args=[sys.executable,ROOT/'examples/language/builds.py']
    if source_root:
        args.extend(['--source',source_root])
    if not binary:
        args.append('--offline')
    env=os.environ.copy()
    if binary:
        env['MANTRA_BIN']=str(binary)
    subprocess.run(args,env=env,check=True)
    data=entries()
    catalog=json.loads((ROOT/'reference/catalog.json').read_text())
    assert {name[4:] for name in catalog['commands'] if name.startswith('dsl ')}==set(DSL)
    assert any(x['key']==KEY for x in json.loads((ROOT/'contents.json').read_text()))
    body=(ROOT/'chapters'/f'{KEY}.qmd').read_text()
    assert body.count(MARKER)==1
    source=(EXAMPLE/'pair.mantra').read_text()
    block=source.split('Subject variability IIV')[1].split('\n\n')[0]
    assert 'Subject variability IIV'+block in body
    package=json.loads((EXAMPLE/'pair.json').read_text())
    model=package['scientific_model']
    block,=model['random_effects']
    assert block['effects']==['ETA_CL','ETA_V']
    assert [round(x,8) for row in block['covariance'] for x in row]==[.09,.03,.03,.04]
    assert model['components'][0]['clearance']=='CL_i'
    assert model['endpoints'][0]['likelihood']==dict(kind='proportional_normal',sigma_prop='SIGMA_PROP')
    files={file_url(p) for p in ATLAS.glob('*.mantra')}
    used={link for row in data.values() for _,_,link in row['samples']}
    language_events.verify_page(body)
    language_contract.verify(body,binary,source_root)
    for name in ('condition','series'):
        url=file_url(ATLAS/(name+'.mantra'))
        assert url in body
        used.add(url)
    assert files<=used,files-used
    if source_root:
        language_events.verify_source(source_root)
    if binary:
        verify_examples(binary,source_root)
        language_events.check_schedules(binary)
        with tempfile.TemporaryDirectory() as tmp:
            def run(*args,status=0):
                r=subprocess.run([binary,'dsl',*args],cwd=tmp,capture_output=True,text=True)
                assert r.returncode==status,(args,r.stdout,r.stderr)
                return r.stdout
            assert run('reference')==SNAPSHOT.read_text()
            path=Path(tmp)/'pair.mantra'
            path.write_text(source)
            a=json.loads(run('check',path,'--format','json'))
            assert [d['code'] for d in a['diagnostics']]==['resolved_value']*3
            run('build',path,'-o','pair.json')
            assert json.loads((Path(tmp)/'pair.json').read_text())==package
            run('export','pair.json','-o','roundtrip.mantra')
            b=json.loads(run('check','roundtrip.mantra','--format','json'))
            assert a['canonical_digest']==b['canonical_digest']
            assert a['semantic_hash']==b['semantic_hash']
            for line,code in [('    correlation ETA_CL, ETA_V = 0.5','covariance_not_stated'),
                              ('    Structure = dense','structure_not_stated')]:
                path.write_text(source.replace(line,''))
                result=json.loads(run('check',path,'--format','json',status=1))
                assert code in [d['code'] for d in result['diagnostics']],result
    for file in (ROOT/'examples/library/dsl').glob('*.mantra'):
        for line in file.read_text().splitlines():
            if line and (not line[0].isspace() or line.strip().startswith(('Type = ', 'Likelihood = '))):
                assert source_key(line) in data, (file, line)
    print('Checked',len(data),'language entries and covariance translation.')


def location(key):
    return {'local-modules':'sec-local-modules','extensions':'sec-atlas-extensions','reading':'sec-reading-language','translation':'sec-pair-translation',
            'search':'language-search','diagnostics':'lang-diagnostics'}.get(key,'lang-'+key)


def link(key,label):
    return f'<a href="{KEY}.html#{location(key)}">{escape(label)}</a>'


def target(row):
    key=row['key']
    if row['group']=='Diagnostics':
        return ('commands.html#cmd-dsl-check','Check a document')
    if key in ('composition','exposure','data','settings','scale-law') or key.endswith('-module'):
        cmd='expand' if key.endswith('-module') else 'fit' if key in ('data','settings') else 'build'
        return ('commands.html#cmd-dsl-'+cmd,'mantra dsl '+cmd)
    if key in DEST:
        return ('artifacts.html#doc-'+DEST[key],'Artifact definition')
    if row['group']=='Requests and builds':
        return ('commands.html#cmd-dsl-build','Build a document')
    return ('artifacts.html#doc-model-package','Model package')


def printed():
    out=[]
    last=None
    data=entries()
    for k,r in data.items():
        if r['group']!=last:
            last=r['group']
            out.append('## '+last)
        url=BOOK+KEY+'.html#lang-'+k
        label=r['label']
        if last=='Diagnostics':
            out.append(f'[`{label}`]({url})  '+r['meaning'])
            continue
        out.append(f'### [{label}]({url})')
        out.append('`'+r['field']+'`')
        out.append(r['meaning'])
        if k in MODULES:
            out.append(' · '.join(f'[{title}]({BOOK}{path})' for title,path in module_links(k)))
            out.append('`mantra dsl extensions --source '+module_id(k)+'`')
        if k=='model':
            out.append('[Package fields and accepted doses]('+BOOK+'artifacts.html#sec-package-requirements)')
        if related_links(data,k):
            out.append(' · '.join(f'[{name}]({BOOK}{KEY}.html#{anchor})' for anchor,name in related_links(data,k)))
        for title,sample,link in r['samples']:
            dest=link if link.startswith('https:') else BOOK+link
            out.append(f'[{title} · complete source]({dest})')
            lines=[]
            for line in sample.splitlines():
                lines.extend(textwrap.wrap(line,65,subsequent_indent='      ',break_long_words=False,
                                          break_on_hyphens=False,replace_whitespace=False) or [''])
            out.append('```text\n'+'\n'.join(lines)+'\n```')
        for name,detail in r['guide']:
            out.append(f'**{name}**  {detail}')
    return '\n\n'.join(out)


def formatted(detail):
    return re.sub(r'`([^`]+)`',r'<code>\1</code>',escape(detail))


def lab_files():
    lab=ROOT/'examples/language/lab'
    studies=ROOT/'examples/library/studies'
    files={f'source/{file}':lab/file for file in
           ('model.mantra','mantra.lua','mantra.lock','modules/assay.lua','modules/lab.lua')}
    return dict(files, **{'events.json':ROOT/'examples/oral/events.json',
                          'LICENSE':studies/'LICENSE','NOTICE':studies/'NOTICE'})


def insert(base):
    from zipfile import ZipFile, ZIP_DEFLATED
    from atlas import search
    import shutil
    data=entries()
    shutil.copytree(BUNDLED,base/'extensions')
    with ZipFile(base/'extensions/lab.zip','w',ZIP_DEFLATED) as kit:
        for name,path in lab_files().items():
            kit.write(path,name)
    page=base/(KEY+'.html')
    html=page.read_text()
    assert html.count(MARKER)==1
    records=[]
    groups=list(dict.fromkeys(r['group'] for r in data.values()))
    out=['''<div class="atlas language-index">
<div class="atlas-tools">
<label for="language-search">Find a declaration, package field or diagnostic</label>
<input type="search" id="language-search" placeholder="Try covariance, KAPPA_CL or wrong_class" autocomplete="off">
<span role="status" id="language-count"></span></div>''']
    slug=lambda name: 'lang-'+name.lower().replace(' ','-')
    out.append('<nav aria-label="Language topics">'+''.join(
        f'<a href="#{slug(g)}">{g}</a>' for g in groups)+'</nav>')
    out.append('<p id="lang-empty" hidden>No matches. Try a shorter phrase or <button type="button">clear the search</button>.</p>')
    for g in groups:
        out.append(f'<section class="lang-group"><h3 id="{slug(g)}">{g}</h3>')
        for k,r in data.items():
            if r['group']!=g:
                continue
            anchor='lang-'+k
            label,meaning,field,example=(r[x] for x in ('label','meaning','field','example'))
            out.append(f'<details class="atlas-item" id="{anchor}"><summary><code>{escape(label)}</code>')
            if field:
                out.append('<span>'+escape(field)+'</span>')
            out.append('</summary><div class="atlas-content"><p>'+escape(meaning)+'</p>')
            if k=='model':
                out.append('<p><a href="artifacts.html#sec-package-requirements">Package fields and accepted doses</a></p>')
            if related_links(data,k):
                out.append('<p class="lang-related">'+' · '.join(
                    f'<a href="#{anchor}">{escape(name)}</a>' for anchor,name in related_links(data,k))+'</p>')
            for title,sample,url in r['samples']:
                out.append(f'<p class="lang-example"><strong>{title}</strong> · '
                           f'<a href="{url}">Complete source</a></p>'
                           f'<pre><code>{escape(sample)}</code></pre>')
            if r['guide']:
                out.append('<dl class="lang-values">')
                for name,detail in r['guide']:
                    out.append(f'<dt>{escape(name)}</dt><dd>{formatted(detail)}</dd>')
                out.append('</dl>')
            extras=[]
            if k in MODULES:
                module=module_id(k)
                command='mantra dsl extensions --source '+module
                lua=(BUNDLED/(module+'.lua')).read_text()
                expanded=(BUNDLED/(module+'.expanded.mantra')).read_text()
                extras=[command,lua,expanded]
                out.append('<p><a href="#sec-atlas-extensions">How to use the extension</a> · '
                           '<a href="model-language.html#sec-language-modules">Worked examples</a></p>')
                out.append('<p>Download ' + ' · '.join(
                    f'<a href="{path}" download>{title}</a>' for title,path in module_links(k))+'</p>')
                out.append(f'<pre><code>{command}</code></pre>')
                for name,listing in [('Expanded model',expanded),('Lua source for '+module,lua)]:
                    out.append(f'<details class="lang-source"><summary>{name}</summary>'
                               f'<pre><code>{escape(listing)}</code></pre></details>')
            dest,txt=target(r)
            links=[f'<a href="#{anchor}">Permalink</a>',f'<a href="{dest}">{txt}</a>']
            if example!='-':
                links.append(f'<a href="model-library.html#dsl-{example}">{example}.mantra</a>')
            if k=='expand':
                links.append('<a href="model-language.html#sec-language-recipes">Worked Lua expansion</a>')
            out.append('<p>'+' · '.join(links)+'</p></div></details>')
            content=' '.join([g,label,field,meaning,example,*extras,
                              *(sample for _,sample,_ in r['samples']),
                              *(name+' '+detail.replace('`','') for name,detail in r['guide'])])
            records.append(search(KEY,anchor,TITLE,label,content))
        out.append('</section>')
    out.append('</div><script defer src="assets/language.js"></script>')
    shutil.copyfile('assets/language.js',base/'assets/language.js')
    page.write_text(html.replace(MARKER,'\n'.join(out)))
    path=base/'search.json'
    path.write_text(json.dumps(json.loads(path.read_text())+records,ensure_ascii=False))
