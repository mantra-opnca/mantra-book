"""Check a new fit and keep only the non-identifying values used in print."""
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from generate import trial, concentration

def check(data):
    pop = data["population_evaluation"]
    assert data["converged"] and pop["objective_name"] == "LaplaceContinuous"
    assert pop["total_subjects"] == pop["evaluated_subjects"] == 30 and pop["failed_subjects"] == 0
    assert not data["boundary_diagnostics"]
    assert all(x["converged"] for x in pop["subjects"])
    first = next(x for x in pop["subjects"] if x["subject"] == "P01")
    model = data["model"]
    values = {x["id"]: x["value"] for x in model["parameters"]}
    values.update(omega=math.sqrt(model["random_effects"][0]["covariance"][0][0]),
                  eta=first["eta"][0], objective=data["objective"])
    for p in first["predictions"]:
        predicted = concentration(p["time"], values["CL"]*math.exp(values["eta"]),
                                  values["V"], values["KA"])
        assert abs(predicted-p["prediction"]) < 1e-8
    return values

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    assert trial() == json.loads((root/"events.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        for f in ("events.json", "model.json"):
            shutil.copy(root/f, tmp)
        def run(*args):
            return subprocess.check_output(["mantra", *args], cwd=tmp)
        assert json.loads(run("model","check","model.json"))["compiles"]
        run("validate-data","events.json")
        run("fit","model.json","events.json","--threads","1","--output","fit.json","--bundle","run")
        assert json.loads(run("verify-bundle","run"))["valid"]
        actual=check(json.loads((Path(tmp)/"fit.json").read_text()))
        expected=json.loads((root/"results.json").read_text())
        for k,v in actual.items():
            assert abs(expected["values"][k]-v)<1e-5, (k,v)
        print(run("--version").decode().strip(),hashlib.sha256(Path(shutil.which("mantra")).read_bytes()).hexdigest())
        assert json.loads((Path(tmp)/"run/runtime-policy.json").read_text())["num_threads"]==1
        run("fit","model.json","events.json","--threads","1","--max-iterations","1","--output","short.json")
        assert not json.loads((Path(tmp)/"short.json").read_text())["converged"]
        trial_data=trial()
        row=trial_data["records"][5]
        assert (row["subject"],row["time"])==("P01",8)
        row.update(kind="missing_observation")
        omitted=row.pop("value")
        (Path(tmp)/"omit.json").write_text(json.dumps(trial_data))
        run("fit","model.json","omit.json","--threads","1","--output","refit.json")
        refit=json.loads((Path(tmp)/"refit.json").read_text())
        pop=refit["population_evaluation"]
        assert refit["converged"] and pop["failed_subjects"]==0 and pop["evaluated_subjects"]==30
        p=pop["subjects"][0]["predictions"][4]
        assert (p["subject"],p["time"],p["record_state"])==("P01",8,"missing")
        assert abs(p["prediction"]-1.13151373)<1e-5
        print("P01 at 8 hours", omitted, "prediction on omission", p["prediction"])
        print(actual)
