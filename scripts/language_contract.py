"""Project the installed schema and parser into the reader index. Check the executable separately."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT/'reference/language-contract.json'
LAB = ROOT/'examples/language'
SCHEMA = 'model-package.schema.json'
DISTRIBUTIONS = 'crates/mantra-model/src/distributions.rs'
RELATIONS = 'crates/mantra-model/src/parameter_relations.rs'
DOMAINS = dict(Positive='positive', Real='real', Unit='between 0 and 1, excluding both',
               Integer='integer', PositiveInteger='positive integer')


def labels(schema):
    values=list(schema.get('enum',[]))
    for v in schema.get('oneOf',[]):
        values.extend(v.get('enum',[]))
        if 'const' in v:
            values.append(v['const'])
    return values


def fields(obj):
    keys=set(obj['properties'])-{'kind','id'}
    required=set(obj.get('required',[]))
    return [sorted(keys & required),sorted(keys-required)]


def project(schema):
    defs=schema['$defs']
    out={'capabilities':schema['properties']['capability_requirements'],
         'relations':sorted(defs['ParameterRelation']['properties']),
         'routes':{name:sorted(defs[name]['properties']) for name in
                   ['OneCompartmentRoutes','MatrixExponentialRoutes','TransitRoutes']},
         'sections':{}, 'sha256':sha256(json.dumps(schema,sort_keys=True).encode()).hexdigest()}
    for name in ['RelationKind','RelationForm','AdministrationRoute','DistributionFamily']:
        out[name]=labels(defs[name])
    for name in ['StructuralComponent','ObservationLikelihood','RandomEffectTransform']:
        out[name]={v['properties']['kind']['const']:fields(v) for v in defs[name]['oneOf']}
    # Declarations in vocabulary.rs use the systematic field reader as well as spelling tables.
    for field,value in defs['ScientificModel']['properties'].items():
        row=value.get('items',value.get('anyOf',[value])[0])
        if '$ref' in row:
            shape=defs[row['$ref'].split('/')[-1]]
            if 'properties' in shape:
                out['sections'][field]=fields(shape)
    return out


def family_arguments(source,families):
    """Read the specs and their definitions. Refuse a partially understood match table."""
    text=(source/DISTRIBUTIONS).read_text()
    names=dict(re.findall(r'Self::(\w+) => "([a-z0-9_]+)"',text))
    specs=text.split('pub fn param_specs(')[1].split('pub fn parameter_meaning(')[0]
    meanings=text.split('pub fn parameter_meaning(')[1].split('_ => return None')[0]
    meaning={}
    for variants,params,detail in re.findall(r'\((Self::\w+(?: \| Self::\w+)*), ("[^"]+"(?: \| "[^"]+")*)\) =>\s*"([^"]+)"',meanings):
        for variant in re.findall(r'Self::(\w+)',variants):
            for param in re.findall('"([^"]+)"',params):
                meaning[variant,param]=detail.replace('_of_log',' of log').replace('sd of log','standard deviation of the log')
    result={}
    for match in re.finditer(r'(?m)^            (Self::\w+(?: \| Self::\w+)*) => (.*?)(?=^            Self::|^        \}\))',specs,re.S):
        for variant in re.findall(r'Self::(\w+)',match[1]):
            row={}
            for const,name,domain in re.findall(r'(constant_)?spec\("(\w+)", (\w+)\)',match[2]):
                row[name]=[meaning[variant,name],DOMAINS[domain],bool(const)]
            assert row,variant
            result[names[variant]]=row
    assert set(result)==set(families),set(families)^set(result)
    return result


def capture(source):
    schema=project(json.loads((source/'schemas'/SCHEMA).read_text()))
    files=[*sorted((source/'crates/mantra-model-text/src').rglob('*.rs')),
           source/RELATIONS,source/DISTRIBUTIONS,
           source/'crates/mantra-authoring/src/expression_text.rs',
           source/'crates/mantra-authoring/src/grammar_text.rs']
    return {'schema':schema,'arguments':family_arguments(source,schema['DistributionFamily']),
            'reader':{p.relative_to(source).as_posix():sha256(p.read_bytes()).hexdigest() for p in files}}


def codes(values):
    return ', '.join('`'+x+'`' for x in values)


def family_call(name,args):
    """A complete call for an endpoint with a real linear predictor."""
    values={key:'0.5' if domain.startswith('between') else '1' for key,(_,domain,_) in args.items()}
    if name=='ordered_logistic':
        values['d2']='1'
    if name=='discrete_uniform':
        return None
    preferred=['mu','theta','eta','lambda','xi','p']
    key=next(k for k in preferred+list(args) if k in args and not args[k][2])
    domain=args[key][1]
    values[key]={'real':'prediction','positive':'exp(prediction)'}.get(domain,'expit(prediction)')
    return name+'('+', '.join(k+' = '+v for k,v in values.items())+')'


def describe(fields):
    required,optional=fields
    if required:
        start='The schema requires '+codes(required)+'.'
    else:
        start='The schema requires no further fields.'
    return start+(' It also accepts '+codes(optional)+'.' if optional else '')


def guides(notes):
    snapshot=json.loads(SNAP.read_text())
    schema=snapshot['schema']
    for key,group,selector in [('component','StructuralComponent','Type'),('observe','ObservationLikelihood','Likelihood')]:
        notes[key].append(('Package fields',f'The `{selector}` row chooses a kind. The entries below give the JSON keys for each kind, apart from `kind` and the component identifier. Optional fields can become necessary in a particular combination.'))
        for kind,names in schema[group].items():
            notes[key].append((kind.replace('_',' ').capitalize(),'`'+kind+'`. '+describe(names)))
    for key,field in [('bounded','bounded_variability'),('transform','random_effect_transforms'),
                      ('residual-effect','residual_effects'),('network','networks'),
                      ('chain','hidden_markov_chains'),('lumped','iov_lumped'),
                      ('processed','processed_values'),('register','model_event_registers'),
                      ('spatial','spatial_fields'),('mixture','population_mixture'),('cohort','gauss_hermite_cohort'),
                      ('doses','dose_values'),('frem','frem'),('units','unit_definitions')]:
        notes[key].append(('JSON fields',describe(schema['sections'][field])))
    for family,args in snapshot['arguments'].items():
        call=family_call(family,args)
        parts=['`'+call+'`.'] if call else ['A standalone endpoint refuses this family because both limits must be constants and neither can depend on the prediction.']
        for arg,(meaning,domain,constant) in args.items():
            if meaning=='sd':
                meaning='standard deviation'
            if family=='neg_binomial_2' and arg=='phi':
                meaning='dispersion. The variance equals the mean plus the squared mean divided by `phi`'
            if family=='weibull_ph' and arg=='lambda':
                meaning='hazard scale'
            if family=='ordered_logistic' and arg=='eta':
                meaning='linear predictor for the cumulative probability'
            if family=='shifted_binomial' and arg=='n':
                meaning='number of trials for the response minus one'
            qualifier=domain+(' constant' if constant else '')
            parts.append(f'`{arg}` ({qualifier}) gives the {meaning}.')
        notes['family'].append((family,' '.join(parts)))
    return notes


def coverage(index):
    schema=json.loads(SNAP.read_text())['schema']
    def text(key):
        return ' '.join(n+' '+d for n,d in index[key]['guide'])
    guide=text('relation')
    for field in schema['relations']:
        if field!='id':
            assert field.capitalize() in dict(index['relation']['guide']),field
    for name in schema['RelationKind']+schema['RelationForm']:
        assert '`'+name+'`' in guide,name
    for name in schema['DistributionFamily']:
        assert name in dict(index['family']['guide']),name
    for name in schema['RandomEffectTransform']:
        assert name in text('transform'),name
    for group,key in [('ObservationLikelihood','observe'),('StructuralComponent','component')]:
        for tag in schema[group]:
            assert '`'+tag+'`' in text(key),tag
    assert schema['capabilities']=={'type':'array','items':{'type':'string'},'default':[]}
    artifact=(ROOT/'chapters/artifacts.qmd').read_text().split('{#sec-package-requirements}')[1].split('## Requests')[0]
    for name in schema['AdministrationRoute']+schema['routes']['OneCompartmentRoutes']:
        assert '`route.'+name+'`' in artifact and '`route.'+name+'`' in text('model'),name


def verify(body,binary,source):
    snapshot=json.loads(SNAP.read_text())
    schema=snapshot['schema']
    if source:
        current=capture(Path(source))
        changed=[k for k in current if current[k]!=snapshot[k]]
        assert not changed,('Review language-contract.json against MANTRA',changed,
                            [k for k,v in current['reader'].items() if snapshot['reader'].get(k)!=v])
    examples={p.stem:p.read_text() for p in sorted((LAB/'relations').glob('*.mantra'))}
    assert set(examples)==set(schema['RelationKind'])|{'sd','variance'}
    for key in examples:
        assert 'examples/language/relations/'+key+'.mantra' in body,key
    names=(LAB/'names.mantra').read_text()
    for first,last,documents in [('sec-language-names','### Numbers',[names]),
                                  ('sec-language-relations','## Translating an IV',examples.values())]:
        section=body.split('{#'+first+'}')[1].split(last)[0]
        blocks=re.findall(r'^~{3}text\n(.*?)^~{3}$',section,re.M|re.S)
        assert blocks and all(any(block in doc for doc in documents) for block in blocks),blocks
    if not binary:
        return
    with tempfile.TemporaryDirectory() as directory:
        out=Path(directory)
        def run(*args,ok=True):
            p=subprocess.run([binary,*args],cwd=out,text=True,capture_output=True)
            assert (p.returncode==0)==ok,(args,p.stderr[:500])
            return p.stdout
        run('schema','--output-dir','schemas')
        assert project(json.loads((out/'schemas'/SCHEMA).read_text()))==schema,'Review model package schema'
        for kind,tag in [('component','one_compartment_linear'),('likelihood','distribution'),('operation','relate_parameters')]:
            run('model','explain',kind,tag,'--format','text')
        run('document','show','--schema','model-package','--at','/capability_requirements','--depth','1')
        def doc(name):
            return json.loads((out/name).read_text())
        def check(text,error=None):
            (out/'test.mantra').write_text(text)
            result=json.loads(run('dsl','check','test.mantra','--format','json',ok=not error))
            if error:
                assert error in {d['code'] for d in result['diagnostics']},result['diagnostics']
        def build(text):
            (out/'test.mantra').write_text(text)
            return json.loads(run('dsl','build','test.mantra'))
        for name,text in examples.items():
            model=build(text)['scientific_model']
            relation,=model['parameter_relations']
            expected={'lt':'ratio','le':'ratio','ge':'difference','gt':'difference','sd':'sd','variance':'variance'}
            assert relation['kind']==('factor' if name in ('sd','variance') else name)
            assert relation.get('form')==expected.get(name)
            assert ('auxiliary' in relation)==(name!='same')
            params={p['id']:p['value'] for p in model['parameters']}
            if 'block' in relation:
                assert relation['block']=='IIV' and params['scale']==(2 if name=='sd' else 4)
                assert model['random_effects'][0]['covariance']==[[.09,0],[0,.36]]
            else:
                assert params['CL']==5 and params['CL_B']==dict(same=5,factor=10,gt=6,ge=5,lt=4,le=5)[name]
                if name=='factor':
                    assert relation['source']==['CL','V'] and relation['dependent']==['CL_B','V_B']
                    assert params['V']==50 and params['V_B']==100 and params['multiplier']==2
        for n,old,new in [('gt','    Form = difference',''),('lt','Form = ratio','Form = difference'),
                          ('gt','gap  = 1','gap  = 2'),('factor','Source = CL, V','Source = CL'),
                          ('same','Kind = same','Kind = same\n    Auxiliary = V')]:
            assert old in examples[n],old
            check(examples[n].replace(old,new),'compiler')
        assert build((LAB/'zero.mantra').read_text())['scientific_model']['components'][0]['kind']=='one_compartment_zero_order_elimination'
        for folder,args in [('explicit',['--build','Prior sensitivity']),('default',[])]:
            run('dsl','build',LAB/'names.mantra',*args,'--out-dir',folder)
            assert doc(folder+'/manifest.json')['build']['name']=='Prior sensitivity'
            assert doc(folder+'/model.json')['scientific_model']['id']=='Oral PK'
            assert doc(folder+'/held.json')['held']==[{'kind':'parameter','id':'V'}]
        for before,after,code in [
            ('"Oral PK"','Oral PK','heading_name'),('"hold-V"','hold-V','name'),
            ('"hold-V"','"base"','reserved_name'),('"hold-V"','"none"','reserved_name'),
            ('Held parameters = "hold-V"','Held parameters = "hold-v"','unknown_section'),
            ('Structural parameters','Structural_parameters','unknown_heading'),
            ('Held parameters','Held-parameters','unknown_heading'),
            ('"hold-V"','trial.hold_V',None),('"hold-V"','"3"',None),
            ('"Oral PK"','2025_trial',None),('"Oral PK"','"event"',None),
            ('"Prior sensitivity"','"trial-1"',None),('Model "Oral PK"','Model "Oral PK":',None)]:
            check(names.replace(before,after),code)
        pair=(ROOT/'examples/translation/pair.mantra').read_text()
        # A family exists in the schema even if it cannot bind a prediction on its own.
        template=pair.split('    Likelihood =')[0]
        template=template[:template.index('Residual parameters')]+template[template.index('Subject variability'):]
        for family,args in snapshot['arguments'].items():
            call=family_call(family,args)
            if call:
                law=build(template+'    Likelihood = '+call+'\n')['scientific_model']['endpoints'][0]['likelihood']
                assert law['kind']=='distribution' and law['family']==family
                assert set(law['parameters'])==set(args)|({'d2'} if family=='ordered_logistic' else set())
            else:
                check(template+'    Likelihood = discrete_uniform(lower = 1, upper = 3)\n','compiler')
        ref=build(pair)
        for word in ['iv-bolus','IV_BOLUS','iv bolus']:
            assert build(pair.replace('IV bolus',word))==ref
        assert build(pair.replace('CL = 5','"CL" = 5'))==ref
        check(pair.replace('ETA_CL','"eta CL"').replace('exp("eta CL")','exp(random_effect("eta CL"))'))
        label=pair.replace('CL = 5','"renal clearance" = 5')
        check(label.replace('CL *','fixed("renal clearance") *'))
        check(label.replace('CL *','"renal clearance" *'),'unreadable')
        check(pair.replace('IV bolus','infusion'))
        check(pair.replace('central concentration','compartment(A)'),'compiler')
        plain=pair.replace('Model one-compartment-iv-bolus','Model PK')
        for entry,values in [('nothing',[]),('Nothing',['Nothing']),('"nothing"',['nothing']),
                            ('trial, trial, "study-site.assay"',['trial','trial','study-site.assay']),
                            ('first\n    Requires = first',['first'])]:
            assert build(plain.replace('Model PK','Model PK\n    Capabilities = '+entry))['capability_requirements']==values
        check(plain.replace('Model PK','Model PK\n    Capabilities = first\n    Requires = second'),'duplicate_field')
        ref.pop('capability_requirements')
        (out/'omit.json').write_text(json.dumps(ref))
        assert build(plain.replace('Model PK','Model PK\n    Requires = first'))['capability_requirements']==['first']
        assert 'Capabilities = nothing' in run('dsl','export','omit.json')
        ref['capability_requirements']=['nothing']
        (out/'sentinel.json').write_text(json.dumps(ref))
        run('dsl','export','sentinel.json',ok=False)


if __name__=='__main__':
    import sys
    if len(sys.argv)!=3 or sys.argv[1]!='--snapshot':
        raise SystemExit('usage: python3 scripts/language_contract.py --snapshot PATH_TO_MANTRA')
    SNAP.write_text(json.dumps(capture(Path(sys.argv[2])),indent=2,sort_keys=True)+'\n')
