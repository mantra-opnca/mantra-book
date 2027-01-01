"""Check Appendix L against the rule schema and the executed rescue schedules."""
from pathlib import Path
import json
import math
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT/'examples/translation'
ATLAS = EXAMPLES/'atlas'
RESCUE = 'model-events-rescue-dosing'
ONE = ROOT/f'examples/library/dsl/{RESCUE}.mantra'
CLAUSE = ', 3 times every 8'
CASES = {
    'series': ('`once`', 'Three, eight hours apart', [7.93, 15.93, 23.93], []),
    'once': ('`once`', 'One', [7.93], []),
    'default': ('`per anchor` (default)', 'One', [7.93, 15.38, 22.82], [30.26]),
}


def sources():
    series=(ATLAS/'series.mantra').read_text()
    once=ONE.read_text()
    assert series.count(CLAUSE)==1 and series.replace(CLAUSE,'')==once
    assert once.count('Lifecycle = once')==1
    return dict(series=series,once=once,default=once.replace('    Lifecycle = once\n',''),
                explicit=once.replace('Lifecycle = once','Lifecycle = per anchor'))


def verify_page(body):
    for label,actions,applied,beyond in CASES.values():
        times=', '.join(map(str,applied))
        last=', '.join(map(str,beyond)) or 'None'
        assert f'| {label} | {actions} | {times} | {last} |' in body
    for name in ('series','condition','register'):
        doc=(ATLAS/(name+'.mantra')).read_text()
        start=doc.index('\nModel event ',doc.index('Model event register count') if name=='register' else 0)
        excerpt=doc[start:doc.index('\nOutputs' if name!='register' else '\nObserve',start)].strip()
        assert excerpt in body, name
    sources()


def verify_source(source):
    source=Path(source)
    data=json.loads((source/f'examples/models/{RESCUE}/events.json').read_text())
    data['records']=[r for r in data['records'] if r['subject']=='s01']
    assert data==json.loads((EXAMPLES/'series-events.json').read_text())
    schema=json.loads((source/'schemas/model-package.schema.json').read_text())
    defs=schema.get('$defs',schema.get('definitions'))
    for name,required,optional in [
        ('ModelEventRule','id trigger events','guard lifecycle priority'),
        ('ModelEventSpec','delay unit action','repeat state_read'),
        ('RepeatSpec','count interval','')]:
        rule=defs[name]
        assert set(rule['required'])==set(required.split()),name
        assert set(rule['properties'])==set(required.split()+optional.split()),name
    assert {v['const'] for v in defs['RuleLifecycle']['oneOf']}=={'once','per_anchor'}
    assert set(defs['StateRead']['enum'])=={'at_trigger','before_application'}
    for name,kinds in [('ModelEventTrigger','state_start record event threshold condition'),
                       ('ModelEventAction','dose reset breakpoint set assign')]:
        assert {r['properties']['kind']['const'] for r in defs[name]['oneOf']}==set(kinds.split()),name


def check_schedules(binary):
    with tempfile.TemporaryDirectory() as directory:
        work=Path(directory)
        def call(*args):
            result=subprocess.run([binary,*args],text=True,capture_output=True,cwd=work)
            assert result.returncode==0,(args,result.stderr)
            return json.loads(result.stdout)
        schedules=sources()
        for name,text in schedules.items():
            (work/'case.mantra').write_text(text)
            package=call('dsl','build','case.mantra')
            rule,=package['scientific_model']['model_events']
            assert rule.get('lifecycle','per_anchor')==('once' if name in ('once','series') else 'per_anchor')
            action,=rule['events']
            if name=='series':
                assert action['repeat']==dict(count=3,interval=dict(source='literal',value=8))
            else:
                assert not action.get('repeat')
            (work/'model.json').write_text(json.dumps(package))
            trace=call('model-events','model.json',EXAMPLES/'series-events.json')
            subject,=trace['subjects']
            assert subject['status']=='resolved' and subject['random_effects']==[0,0]
            _,_,applied,late=CASES['default' if name=='explicit' else name]
            assert (subject['applied'],subject['beyond_horizon'])==(len(applied),len(late))
            events=subject['events']
            assert len(events)==subject['emitted']==len(applied+late)
            assert math.isclose(events[0]['trigger']['time'],math.log(2)/0.1,abs_tol=1e-6)
            for i,event in enumerate(events):
                assert event['status']==('applied' if i<len(applied) else 'beyond_horizon')
                assert event['amount']==500 and round(event['time'],2)==(applied+late)[i]
                assert (event['firing'],event['ordinal'])==((0,i) if name=='series' else (i,0))
                assert math.isclose(event['time']-event['trigger']['time'],1+8*event['ordinal'])
        print('Verified one firing, a three-dose series and per-anchor schedules.')
