"""Reproduce the CV% examples from the book root. Use --offline for arithmetic only."""
import argparse
import json
from math import exp, expm1, fsum, hypot, isclose, log1p, pi, sqrt
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
ORAL = ROOT / "examples/oral"
DOI = "10.1007/s40262-023-01343-2"
# Typical fraction, mean, SD, integration CV%, delta CV%.
ROWS = [(0.1, 0.13387, 0.11253, 84.06, 90),
        (0.5, 0.50000, 0.20828, 41.66, 50),
        (0.9, 0.86613, 0.11253, 12.99, 10)]


def check(value, target, tol=1e-8):
    if not isclose(value, target, abs_tol=tol, rel_tol=0):
        raise ValueError(f"Expected {target} within {tol}, got {value}")


def moments(parameter):
    # Independent midpoint integration in standard normal coordinates.
    grid = [(i + 0.5) / 500 for i in range(-5000, 5000)]
    sample = [(parameter(z), exp(-z*z/2) / (500*sqrt(2*pi))) for z in grid]
    mean = fsum(p*w for p, w in sample)
    sd = sqrt(fsum((p-mean)**2*w for p, w in sample))
    return mean, sd, 100*sd/mean


def bounded(t):
    package = json.loads((ORAL / "model.json").read_text())
    m = package["scientific_model"]
    m["parameters"].append(dict(id="F", role="structural", unit={"symbol": "1"},
                                domain={"bounded": {"lower": 0, "upper": 1}}, value=t))
    clearance = next(p for p in m["individual_parameters"] if p["id"] == "clearance")
    clearance["expression"] = {"op": "fixed", "id": "CL"}
    m["random_effects"] = [dict(id="between", effects=["etaF"], covariance=[[1]])]
    m["individual_parameters"].append(dict(id="fraction", unit={"symbol": "1"},
                                           expression={"op": "fixed", "id": "F"}))
    m["dose_values"] = {"bioavailability": {"source": "individual", "id": "fraction"}}
    m["bounded_variability"] = [dict(id="variation", parameter="fraction",
                                     effects=["etaF"], form="inverse_logit")]
    return package


def box_cox():
    package = json.loads((ORAL / "model.json").read_text())
    m = package["scientific_model"]
    m["parameters"].append(dict(id="shape", role="structural", unit={"symbol": "1"},
                                domain="real", value=-2))
    m["random_effect_transforms"] = [dict(id="skew", effect="etaCL",
                                          transform={"kind": "box_cox", "lambda": "shape"})]
    return package


def run(folder, command, model, name, *options):
    out = folder / (name + ".json")
    subprocess.run([os.environ.get("MANTRA_BIN", "mantra"), command, model,
                    ORAL / "events.json", *options, "--output", out],
                   check=True, stdout=subprocess.DEVNULL)
    return json.loads(out.read_text())


def verify(report, key, typical, omega, chart, expected, delta):
    row, = report["variability"]
    provenance = row["provenance"]
    if (row["parameter_id"] != key or row["eta_id"] != "eta"+key or
            provenance["chart"] != chart or provenance["quadrature_nodes"] != 32 or
            "Gauss-Hermite" not in provenance["quadrature_method"] or
            DOI not in provenance["literature_reference"]):
        raise ValueError(row)
    check(row["typical_value"], typical)
    check(row["omega"], omega)
    check(row["intrinsic_riemannian_dispersion"], omega)
    mean, sd, cv = expected
    check(row["natural_mean"], mean)
    check(row["natural_standard_deviation"], sd)
    check(row["natural_variance"], sd**2)
    check(row["conventional_integration_cv_percent"], cv, 1e-6)
    check(row["conventional_delta_cv_percent"], delta)
    print(f"{key} {typical:.5f}   mean {mean:.5f}   SD {sd:.5f}   "
          f"integration CV {cv:.2f}%   delta CV {delta:.2f}%")


def study(folder, offline, source):
    oral = ORAL / "model.json"
    start = json.loads(oral.read_text())["scientific_model"]
    cl = next(p["value"] for p in start["parameters"] if p["id"] == "CL")
    omega = sqrt(start["random_effects"][0]["covariance"][0][0])
    values = json.loads((ORAL / "results.json").read_text())["values"]
    for fitted, typical, sd, reference in [(False, cl, omega, 30.69),
                                           (True, values["CL"], values["omega"], 20.62)]:
        expected = moments(lambda z: typical*exp(sd*z))
        check(expected[2], 100*sqrt(expm1(sd**2)))
        check(expected[2], reference, 0.005)
        if not offline:
            if not fitted:
                report = run(folder, "diagnostics", oral, "start")
            else:
                fit = run(folder, "fit", oral, "fit", "--threads", "1", "--bundle", folder/"run")
                report = json.loads((folder/"run/diagnostics.json").read_text())
                if report["variability"] != fit["diagnostics"]["variability"]:
                    raise ValueError("Fit and bundle disagree")
                variance = next(p for p in fit["uncertainty"]["parameter_summaries"]
                                if p["descriptor"]["parameter"] == "omega_variance[etaCL]")
                check(variance["natural"]["estimate"], sd**2)
                check(variance["relative_standard_error_percent"], 26.21, 0.005)
                se = variance["natural"]["standard_deviation"]
                check(50*exp(sd**2)*se/sqrt(expm1(sd**2)), 2.76, 0.005)
            verify(report, "CL", typical, sd, "log_positive", expected, 100*sd)

    if source:
        evidence = json.loads((source / "validation/bounded_variability/reports/"
                               "bounded_variability_report.json").read_text())
    for t, mean, sd, cv, delta in ROWS:
        expected = moments(lambda z: 1/(1+(1-t)/t*exp(-z)))
        check(expected[0], mean, 0.000005)
        check(expected[1], sd, 0.000005)
        check(expected[2], cv, 0.005)
        check(100*(1-t), delta)
        if source:
            row, = [r for r in evidence["unit_interval_grid"]
                    if r["typical_value"] == t and r["omega"] == 1]
            for k in ("integration_cv_percent", "simpson_oracle_cv_percent"):
                check(row[k], expected[2], 1e-6)
            check(row["delta_cv_percent"], delta)
        if not offline:
            model = folder / f"fraction-{t}.json"
            model.write_text(json.dumps(bounded(t), indent=2))
            report = run(folder, "diagnostics", model, f"diagnostics-{t}")
            verify(report, "F", t, 1, "scaled_logit_bounded", expected, delta)

    expected = moments(lambda z: cl*exp(expm1(-2*omega*z)/-2))
    check(expected[2], 29.66, 0.005)
    if not offline:
        model = folder / "box-cox.json"
        model.write_text(json.dumps(box_cox(), indent=2))
        verify(run(folder, "diagnostics", model, "skew"), "CL", cl, omega,
               "log_positive", expected, 100*omega)
    check(log1p(0.30**2), 0.08618, 0.000005)
    check(100*hypot(0.08, 0.08)/0.8, 14.14, 0.005)
    for v, cv in [(0.04, 20.20), (0.01, 10.03), (0.05, 22.64), (0.13, 37.26)]:
        check(100*sqrt(expm1(v)), cv, 0.005)
    # Independent subject and occasion effects on a logit with typical fraction 0.5.
    total = moments(lambda z: 1/(1+exp(-sqrt(0.05)*z)))
    check(total[2], 11.04, 0.005)
    if source:
        row, = [r for r in evidence["iov_decomposition"]
                if r["omega_iiv"] == 0.2 and r["pi_iov"] == 0.1]
        check(row["total_cv_percent"], total[2])
        check(row["iiv_natural_variance"] + row["iov_natural_variance"], total[1]**2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="MANTRA source for the validation grid")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--output", type=Path, help="Retain packages and results in a new folder")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir()
        study(args.output, args.offline, args.source)
    else:
        with TemporaryDirectory() as folder:
            study(Path(folder), args.offline, args.source)
    print("CV calculations verified.")
