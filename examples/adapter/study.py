"""Repeat the PharmPy exercises from Appendices H and I with the oral study."""
import argparse
from copy import deepcopy
import json
from math import exp
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ORAL = HERE.parent / "oral"


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    return path


def by_id(package):
    return {p["id"]: p for p in package["scientific_model"]["parameters"]}


def translate(work, package, times):
    from mantra_pharmpy import to_pharmpy, from_pharmpy, evaluate_pharmpy_predictions
    import pharmpy.modeling as pm

    def accepted(name, pair):
        result, cert = pair
        write(work / f"{name}.certificate.json", cert)
        if not cert["accepted"] or cert["lossy_approved"]:
            raise ValueError(cert["entries"])
        return result, cert

    model, _ = accepted("export", to_pharmpy(package))
    control, certificate = accepted("control", from_pharmpy(model))
    assert control == package and certificate["held_parameter_request"] is None

    edited = pm.set_initial_estimates(model, {"KA": 1.25})
    fixed = pm.fix_parameters(edited, ["KA"])
    rebuilt, certificate = accepted("fixed", from_pharmpy(fixed))
    held = certificate["held_parameter_request"]
    assert held == {"schema_version": "mantra.held-parameter-request/v1alpha1",
                    "held": [{"kind": "parameter", "id": "KA"}]}
    expected = deepcopy(package)
    by_id(expected)["KA"]["value"] = 1.25
    assert rebuilt == expected

    peripheral = pm.add_peripheral_compartment(model)
    _, refusal = from_pharmpy(peripheral)
    write(work / "missing-units.certificate.json", refusal)
    missing = {e["construct"] for e in refusal["entries"] if e["class"] == "unsupported"}
    assert not refusal["accepted"] and missing == {
        "units.parameters.POP_QP1", "units.parameters.POP_VP1",
        "units.individual_parameters.QP1", "units.individual_parameters.VP1"}
    units = {"POP_QP1": "L/h", "POP_VP1": "L", "QP1": "L/h", "VP1": "L"}
    two, _ = accepted("two", from_pharmpy(peripheral, unit_overrides=units))
    for name, doc in [("control", control), ("fixed", rebuilt), ("held", held), ("two", two)]:
        write(work / f"{name}.json", doc)
    profiles = {}
    for name, obj in [("control", model), ("two", peripheral)]:
        profiles[name] = evaluate_pharmpy_predictions(obj, times, dose=100, etas={"etaCL": 0.2})
    return profiles


def fit(work, name, model, hold, expected):
    args = ["mantra", "fit", work / model, ORAL / "events.json",
            "--threads", "1", "--max-iterations", "100"]
    if hold:
        args.extend(["--held-request", work / "held.json"])
    output = work / f"{name}-fit.json"
    subprocess.run([*args, "--output", output], check=True)
    result = read(output)
    evaluation = result["population_evaluation"]
    assert evaluation["objective_name"] == "LaplaceContinuous"
    assert evaluation["total_subjects"] == evaluation["evaluated_subjects"] == 30
    assert evaluation["failed_subjects"] == 0
    assert result["converged"] and result["uncertainty"]["qualification"]["qualified"]
    assert result.get("held") == (read(work / "held.json") if hold else None)
    p = {x["id"]: x["value"] for x in result["model"]["parameters"]}
    values = [p["KA"], p["CL"], p["V"], p["SD"], result["objective"]]
    print(name, *[round(x, 6) for x in values])
    for actual, target in zip(values, expected, strict=True):
        assert abs(actual-target) < 1e-5, (name, actual, target)


def exercise(work, offline):
    package = read(ORAL / "model.json")
    events = read(ORAL / "events.json")
    events["records"] = [r for r in events["records"] if r["subject"] == "P01"]
    dose, *observations = events["records"]
    assert (dose["kind"],dose["amount"],dose["time"],dose["administration"]) == (
        "dose",100,0,"extravascular")
    times = [r["time"] for r in observations]
    assert times == [0.5,1,2,4,8,12] and all(r["kind"] == "observation" for r in observations)
    reference = read(HERE / "predictions.json")
    # Independent oral solution at the declared nonzero random effect.
    p = by_id(package)
    k = p["CL"]["value"]*exp(.2)/p["V"]["value"]
    ka = p["KA"]["value"]
    for time, saved in zip(times, reference["control"], strict=True):
        expected = 100*ka/(p["V"]["value"]*(ka-k))*(exp(-k*time)-exp(-ka*time))
        assert abs(expected-saved) < 1e-9
    assert abs(reference["two"][2]-2.247518367) < 1e-9
    if offline:
        return

    profiles = translate(work, package, times)
    cli = [sys.executable, "-m", "mantra_pharmpy.cli"]
    subprocess.run([*cli, "export-model", "fixed.json", "object.json",
                    "--held-request", "held.json", "--certificate", "to-python.json"],
                   cwd=work, check=True)
    subprocess.run([*cli, "import-model", "object.json", "returned.json",
                    "--held-request-output", "returned-held.json",
                    "--certificate", "from-python.json"], cwd=work, check=True)
    for path in ("to-python.json", "from-python.json"):
        cert = read(work / path)
        assert cert["accepted"] and not cert["lossy_approved"]
    assert read(work / "returned.json") == read(work / "fixed.json")
    assert read(work / "returned-held.json") == read(work / "held.json")
    from mantra_pharmpy import compare_predictions
    write(work / "p01.json", events)
    write(work / "eta.json", {"schema": "mantra.simulation-draws/v1alpha1",
          "subjects": [{"subject": "P01", "random_effects": {"etaCL": 0.2}}]})
    write(work / "predictions.json", profiles)
    for name, profile in profiles.items():
        records = work / f"{name}-profile.json"
        subprocess.run(["mantra", "simulate", work / f"{name}.json", work / "p01.json",
                        "--supplied-draws", work / "eta.json", "--no-residual-noise",
                        "--threads", "1", "--output", records], check=True)
        rows = read(records)["records"]
        assert [r["time"] for r in rows] == times
        assert all(r["eta"] == [0.2] and r["subject"] == "P01" and
                   r["record_state"] == "observed" for r in rows)
        report = compare_predictions([r["prediction"] for r in rows], profile, atol=1e-9, rtol=0)
        assert report["passed"] and report["max_abs_diff"] <= 1e-9, report
        assert all(abs(a-b)<1e-9 for a,b in zip(reference[name], profile, strict=True))
        print(name, "max absolute difference (mg/L)", report["max_abs_diff"])

    free = [1.410172,5.054175,25.008368,0.056934,-197.329445]
    fit(work, "control", "control.json", False, free)
    fit(work, "free", "fixed.json", False, free)
    fit(work, "held", "fixed.json", True, [1.25,5.167109,23.676603,0.074409,-156.969585])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", type=Path, help="New directory for the analysis files")
    parser.add_argument("--offline", action="store_true", help="Check the saved arithmetic only")
    args = parser.parse_args()
    if args.directory:
        args.directory.mkdir(parents=True)
        exercise(args.directory, args.offline)
    else:
        with TemporaryDirectory() as temp:
            exercise(Path(temp), args.offline)
