"""Run the three Chapter 2 bindings without modifying the inputs."""
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

root=Path(__file__).parent.resolve()
with TemporaryDirectory() as tmp:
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
        assert len(rows)==12 and {r["source_row"] for r in rows}==set(range(9))
        assert [(r["time"],r["value"]) for r in rows if r['kind']=='series_event']==[(0,94),(8,87)]
        assert rows[-3]["value"]==1.072 and rows[-1]["lloq"]==0.1
        assert rows[-2]["reason"]=="damaged tube"
        dose=next(r for r in rows if r["kind"]=="dose")
        assert dose.pop("amount")==dict(received=1000,corrected=100)[case]
        cuts.append(rows)
    assert cuts[0]==cuts[1]
    print("Both data cuts reconciled. Tied record rejected.")
