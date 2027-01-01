"""Run the Chapter 2 bindings without modifying the inputs."""
import json
import re
import sys
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

root=Path(__file__).parent.resolve()
script=root/'build-binding.sh'
chapter=(root.parents[1]/'chapters/study-data.qmd').read_text()
part=chapter.split('{#sec-build-binding}')[1].split('### Reconciling')[0]
commands='\n\n'.join(re.findall(r'^~{3}sh\n(.*?)\n~{3}$',part,re.M|re.S))
setup='mkdir oral-binding\ncd oral-binding\ncp ../examples/records/corrected.csv .\n'
expected=re.sub(' >>? edits.log','',script.read_text().split('set -eu\n\n')[1].strip())
assert commands==setup+expected,'Check the printed binding commands against build-binding.sh'
assert '\n'.join((root/'corrected.csv').read_text().splitlines()[:3]) in chapter
assert (root/'visit.csv').read_text() in chapter
assert 'sh ../examples/records/visit.sh' in chapter
assert '88.75' in chapter and '90.5' in chapter
if '--offline' in sys.argv:
    print('Checked the printed binding and CSV excerpts.')
    sys.exit(0)


def write_profile(work):
    (work/'corrected.csv').write_bytes((root/'corrected.csv').read_bytes())
    result=run(['sh',script],cwd=work,check=True,capture_output=True,text=True)
    for phrase in ['parse_schema: passed','typed_version: passed','standalone: passed',
                   'context: passed','execution: not_run']:
        assert phrase in result.stdout,phrase
    assert json.loads((work/'binding.json').read_text())==json.loads((root/'binding.json').read_text())
    failed=run(['mantra','document','export','oral.draft.json','--context',f'data={root}/tied.csv',
                '--output','rejected.json'],cwd=work,capture_output=True,text=True)
    assert failed.returncode and 'duplicate explicit event order' in failed.stderr
    assert not (work/'rejected.json').exists()
    print('Built the binding from scratch and verified the failed context check.')


def check_visit(work):
    run(['sh',root/'visit.sh'],cwd=work,check=True,capture_output=True)
    report=json.loads((work/'visit.report.json').read_text())
    assert report['source_record_count']==5 and report['canonical_record_count']==8
    assert [row['canonical_indices'] for row in report['lineage']]==[[0,1,2],[3],[4],[5,6],[7]]
    rows=json.loads((work/'visit.json').read_text())['records']
    assert [(r['order'],r['source_row'],r['kind']) for r in rows if r['time']==8]==[
        (0,1,'observation'),(1,2,'observation'),(2,3,'series_event'),(2,3,'dose')]
    assert [(r['endpoint'],r['value'],r['record_values']['assay_sd'])
            for r in rows if r['kind']=='observation']==[('parent',1.072,0.040),('metabolite',0.315,0.015)]
    assert [(r['time'],r['administration'],r['amount'],r['tags']['formulation'])
            for r in rows if r['kind']=='dose']==[
        (0,'extravascular',100,'tablet'),(8,'extravascular',100,'solution'),(24,'iv',20,'injection')]
    assert [(r['covariate'],r['value']) for r in rows if r['kind']=='covariate_value']==[('WT',71)]
    assert [(r['series'],r['time'],r['value']) for r in rows if r['kind']=='series_event']==[
        ('CRCL',0,94),('CRCL',8,87)]
    print('Checked visit endpoints, assay SDs, dose tags and event order.')


def check_time_units(work):
    # Pair one dose and one sample from visit.csv, both timed from admission.
    header,dose,sample,*_=(root/'visit.csv').read_text().splitlines()
    for minute,elapsed in [(120,360),(2,478)]:
        fields=dose.split(',')
        fields[header.split(',').index('MIN')]=str(minute)
        source=work/f'time-{minute}.csv'
        source.write_text('\n'.join([header,','.join(fields),sample,'']))
        events=source.with_suffix('.json')
        run(['mantra','bind-data',source,'--binding',work/'visit.binding.json',
             '--output',events],check=True,capture_output=True)
        run(['mantra','validate-data',events],check=True,capture_output=True)
        doc=json.loads(events.read_text())
        assert doc['units']['time']=='h'
        times={r['kind']:r['time'] for r in doc['records']}
        assert times['dose']==minute/60 and times['observation']==8
        assert abs(60*(times['observation']-times['dose'])-elapsed)<1e-10
        hours,minutes=divmod(elapsed,60)
        interval=f'{hours} hours'+(f' {minutes} minutes' if minutes else '')
        assert f'| {minute} | 480 | {interval} |' in chapter
    print('Checked elapsed times for two valid readings of the dose time column.')


def check_interpolation(work):
    # A repeated value survives as an independent point only in the second history.
    doc=json.loads((work/'study.json').read_text())
    rows=doc['records']
    assert [(r['source_row'],r['kind']) for r in rows if r['time']==8]==[
        (6,'series_event'),(6,'observation')]
    def at_six():
        points=[(r['time'],r['value']) for r in rows if r.get('series')=='CRCL']
        (t0,v0),(t1,v1)=points[-2:]
        assert t0<6<t1
        return v0+(v1-v0)*(6-t0)/(t1-t0)
    assert at_six()==88.75
    i=next(i for i,r in enumerate(rows) if r['time']==4)
    sample=rows[i]
    first=next(r for r in rows if r.get('series')=='CRCL')
    rows.insert(i,dict(first,time=4,source_row=sample['source_row'],order=sample['order']))
    repeated=work/'repeat.json'
    repeated.write_text(json.dumps(doc))
    run(['mantra','validate-data',repeated],check=True,capture_output=True)
    assert at_six()==90.5
    print('Checked interpolation with and without a separate 4-hour determination.')


with TemporaryDirectory() as tmp:
    write_profile(Path(tmp))
    check_visit(Path(tmp))
    check_time_units(Path(tmp))
    check_interpolation(Path(tmp))
    cuts=[]
    for case in ("received","corrected","tied"):
        out=Path(tmp)/f"{case}.json"
        report=Path(tmp)/f"{case}.report.json"
        cmd=["mantra","bind-data",root/f"{case}.csv","--binding",root/"binding.json",
             "--output",out,"--report-output",report]
        result=run(cmd,capture_output=True)
        info=json.loads(report.read_text())
        assert info["source_record_count"]==9
        if case=="tied":
            assert result.returncode and not out.exists()
            assert "duplicate explicit event order" in info["diagnostics"][0]["message"]
            continue
        result.check_returncode()
        run(["mantra","validate-data",out],check=True,capture_output=True)
        assert info["state_counts"]==dict(censored=1,covariate_value=1,dose=1,excluded=1,
                                         missing=1,observed=5,series_event=2)
        rows=json.loads(out.read_text())["records"]
        if case=='corrected':
            assert json.loads((Path(tmp)/'study.json').read_text())==json.loads(out.read_text())
            generated=json.loads((Path(tmp)/'report.json').read_text())
            for field in ['state_counts','semantic_event_fingerprint','source_record_count','canonical_record_count','conversions']:
                assert generated[field]==info[field],field
        assert len(rows)==12 and {r["source_row"] for r in rows}==set(range(9))
        assert [(r["time"],r["value"]) for r in rows if r['kind']=='series_event']==[(0,94),(8,87)]
        assert rows[-3]["value"]==1.072 and rows[-1]["lloq"]==0.1
        assert rows[-2]["reason"]=="damaged tube"
        dose=next(r for r in rows if r["kind"]=="dose")
        assert dose.pop("amount")==dict(received=1000,corrected=100)[case]
        cuts.append(rows)
    assert cuts[0]==cuts[1]
    print("Both data cuts reconciled. Tied record rejected.")
