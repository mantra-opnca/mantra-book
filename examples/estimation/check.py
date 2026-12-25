"""Reproduce the numerical comparisons in Chapters 7–10 with MANTRA."""
import json
import math
from pathlib import Path
import subprocess
import tempfile
from integrate import integrate, negative_log_joint

here = Path(__file__).resolve().parent
model = here.parent / "oral/model.json"
events = here.parent / "oral/events.json"


def run(*args):
    return json.loads(subprocess.check_output(["mantra", *args], text=True))


def close(x, y, tol=1e-6):
    assert abs(x - y) < tol, (x, y)


def population(report, name):
    assert report["objective_name"] == name
    assert report["total_subjects"] == report["evaluated_subjects"] == 30
    assert report["failed_subjects"] == 0
    p = report["subjects"][0]
    assert p["subject"] == "P01" and p["converged"]
    return p


laplace = "LaplaceContinuous"
base = run("evaluate-population", model, events)
p = population(base, laplace)
close(base["objective"], 2862.576454)
close(p["eta"][0], 0.03004859)
close(p["hessian_log_determinant"], 6.494092)
joint = negative_log_joint(p["eta"][0])
close(joint, 105.595284)
close(joint, p["conditional_nll"])
close(joint + (p["hessian_log_determinant"] - math.log(2 * math.pi)) / 2, 107.923392)
terms = base["objective_decomposition"]
endpoint, = terms["endpoints"]
assert endpoint["records"]["observed"] == 180
close(endpoint["data_nll"], 2789.739989)
shared = {term["term"]: term["nll"] for term in terms["shared"]}
close(shared["random_effect_prior"], 3.362330)
close(shared["laplace_correction"], 69.474134)
close(sum(shared.values()) + endpoint["data_nll"], base["objective"])

with tempfile.TemporaryDirectory() as temp:
    changed = Path(temp) / "cl5.json"
    subprocess.run(["mantra", "model", "set-parameter", model, "CL", "--value", "5",
                    "--require", "compiles", "--output", changed], check=True, stdout=subprocess.DEVNULL)
    p5 = population(run("evaluate-population", changed, events), laplace)
    close(p5["eta"][0], -0.1893466)

# Reconstruct the first conditional-moment update in log clearance.
effects = [s["eta"][0] for s in base["subjects"]]
mean = sum(effects)/30
within = sum(math.exp(-s["hessian_log_determinant"]) for s in base["subjects"])/30
between = sum((e-mean)**2 for e in effects)/30
close(within,.001551)
close(between,.045437)
its = run("fit",model,events,"--optimizer","iterative-two-stage","--population-objective",
          "iterative-two-stage-gaussian","--threads","1")["payload"]["result"]
assert its["stop"]=="fixed_point" and its["total_subjects"]==30
assert len(its["iterations"])==7 and all(row["accepted"] for row in its["iterations"])
first,last = its["iterations"][0],its["iterations"][-1]
close(first["population_moves"][0]["to"],4*math.exp(mean))
close(first["surrogate_after"],-105.115442)
close(first["candidate_laplace_objective"],-99.160959)
close(last["chart_change"],.0000387,1e-7)
close(its["objective"],-197.329306)
close(its["model"]["parameters"][0]["value"],5.053248)
grid = run("evaluate-population", model, events, "--agq-nodes", "7")
g = population(grid, "AdaptiveGaussHermiteContinuous")
assert grid["marginal_approximation"]["nodes_per_subject"] == 7
close(grid["objective"], 2862.564181)
# The serialized per-subject field is shared across approximations.
close(g["laplace_nll"], integrate(3, 6000), 1e-8)
expected = run("evaluate-population", model, events, "--expected-curvature")
e = population(expected, "LaplaceExpectedCurvatureContinuous")
close(expected["objective"], 2860.609635)
close(e["eta"][0], p["eta"][0])
print("P01 and population evaluations reproduced")

for method, limit, n, converged, value in [
    ("rtr", 30, 17, True, -197.329445),
    ("bfgs", 30, 30, False, -196.153838),
    ("bfgs", 100, 38, True, -197.329445),
    ("lbfgs", 30, 30, False, -197.329445),
    ("lbfgs", 100, 32, True, -197.329445),
]:
    fit = run("fit", model, events, "--optimizer", method, "--threads", "1",
              "--max-iterations", str(limit))
    population(fit["population_evaluation"], laplace)
    trace = fit["iterations"]
    assert len(trace) == n and fit["converged"] == converged
    close(fit["objective"], value, 1e-5)
    if method in ("lbfgs", "bfgs"):
        norm = {("bfgs", 30): 164.70536, ("bfgs", 100): 0.000881166,
                ("lbfgs", 30): 0.05145077, ("lbfgs", 100): 0.000014254}[method, limit]
        assert math.isclose(trace[-1]["gradient_norm"], norm, rel_tol=0.001)
        cl = 5.08252 if (method, limit) == ("bfgs", 30) else 5.05418
        assert round(fit["model"]["parameters"][0]["value"], 5) == cl
    if method == "rtr":
        for i, radius, step, objective in [(4, 16, 16, 38.2878914),
                                           (5, 32, 0, 38.2878914),
                                           (6, 8, 8, -40.6339377)]:
            row = trace[i]
            assert row["iteration"] == i
            close(row["objective"], objective)
            close(row["trust_region_radius"], radius)
            close(row["step"], step)
        assert trace[5]["rejection_reason"] == "poor-model-agreement"
        assert trace[4]["gradient_norm"] == trace[5]["gradient_norm"]
        close(trace[-1]["gradient_norm"], 4e-7, 1e-8)
    print(method, limit, n, converged, fit["objective"])

pipeline = run("fit-pipeline", model, events, here / "pipeline.json")
assert pipeline["planned"] == pipeline["ran"] == 2
assert pipeline["failed"] == pipeline["not_run"] == 0
assert pipeline["authoritative_stage"] == "marginal"
for stage, name, cl in zip(pipeline["stages"], ["FirstOrderGaussianContinuous", laplace],
                           [4.751896, 5.054175]):
    header = stage["outcome"]["result"]["header"]
    assert header["converged"] and header["objective_name"] == name
    parameter = header["model"]["parameters"][0]
    assert parameter["id"] == "CL"
    close(parameter["value"], cl)
    print(name, parameter["value"])

fit = run("fit", model, events, "--threads", "1", "--saddle-policy", "audit")
population(fit["population_evaluation"], laplace)
close(fit["objective"], -197.329445)
audit = fit["saddle_audit"]
assert audit["first_stop"] == "gradient"
assert audit["resolved"]["metric"]["kind"] == "unit_reference"
assert audit["audits"][0]["classification"] == "no_negative_curvature_to_tolerance"
print("Convergence trace and saddle audit reproduced")
