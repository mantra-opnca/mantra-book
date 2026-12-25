"""Create separate inputs for the two comparisons. The oral study files remain unchanged."""
from pathlib import Path
import json
import math
import random
import sys

here = Path(__file__).resolve().parent
oral = here.parent / "oral"


def covariate_study(truth=None):
    study = json.loads((oral / "events.json").read_text())
    study["covariates"] = [dict(id="WT", value=dict(type="numeric", unit="kg", lower=30, upper=200),
                               missingness=dict(policy="forbidden"))]
    rng = random.Random(1452)
    rows = []
    for r in study["records"]:
        if r["kind"] == "dose":
            weight = rng.randint(45, 105)
            k = 5 * (weight / 70)**0.75 * math.exp(rng.gauss(0, .20)) / 25
            if truth is not None:
                truth.append((weight, k * 25))
            rows.append(dict(r, source_row=len(rows)))
            rows.append(dict(subject=r["subject"], kind="covariate_value", covariate="WT",
                             value=weight, time=0, source_row=len(rows)))
        else:
            t = r["time"]
            pred = 4 * 1.4 * (math.exp(-k*t) - math.exp(-1.4*t)) / (1.4-k)
            rows.append(dict(r, source_row=len(rows), value=round(pred + rng.gauss(0, .06), 6)))
    study["records"] = rows
    return study


def two_compartments():
    package = json.loads((oral / "model.json").read_text())
    model = package["scientific_model"]
    model["id"] = "oral-distribution"
    for key, name, unit, start in [("Q", "exchange", "L/h", 2), ("VP", "peripheral", "L", 15)]:
        model["parameters"].append(dict(id=key, value=start, domain="positive", role="structural",
                                        unit=dict(symbol=unit)))
        model["individual_parameters"].append(dict(id=name, unit=dict(symbol=unit),
                                                   expression=dict(op="fixed", id=key)))
    model["components"] = [dict(kind="mammillary_linear", id="oral",
                                dosing=dict(mode="depot", depots=[dict(rate_constant="absorption",
                                                                       dosing="bolus")]),
                                central_clearance="clearance", central_volume="volume",
                                peripherals=[dict(clearance="exchange", volume="peripheral")])]
    return package


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True, parents=True)
    for filename, contents in [("weight.json", covariate_study()), ("two.json", two_compartments())]:
        with (folder / filename).open("x") as output:
            output.write(json.dumps(contents, indent=2) + "\n")
