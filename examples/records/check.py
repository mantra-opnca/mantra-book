"""Run the three Chapter 2 bindings without modifying the inputs."""
import json
import re
import sys
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

root=Path(__file__).parent.resolve()
script=root/'build-binding.sh'
part=(root.parents[1]/'chapters/study-data.qmd').read_text().split('{#sec-build-binding}')[1].split('### Reconciling')[0]
commands='\n\n'.join(re.findall(r'^~{3}sh\n(.*?)\n~{3}$',part,re.M|re.S))
setup='mkdir oral-binding\ncd oral-binding\ncp ../examples/records/corrected.csv .\n'
expected=re.sub(' >>? edits.log','',script.read_text().split('set -eu\n\n')[1].strip())
assert commands==setup+expected,'Check the printed binding commands against build-binding.sh'
assert '\n'.join((root/'corrected.csv').read_text().splitlines()[:3]) in (root.parents[1]/'chapters/study-data.qmd').read_text()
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


with TemporaryDirectory() as tmp:
    write_profile(Path(tmp))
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
