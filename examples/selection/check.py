"""Reproduce the selection examples. Use --arithmetic to check the generating study alone."""
from pathlib import Path
from statistics import linear_regression
import json
import math
import sys
import subprocess
import tempfile
from generate import covariate_study, two_compartments, oral, here

truth = []
study = covariate_study(truth)
weights, clearances = zip(*truth)
assert (len(weights), min(weights), max(weights)) == (30, 49, 103)
regression = linear_regression([math.log(w/70) for w in weights], list(map(math.log, clearances)))
assert abs(regression.slope - .3991754) < 1e-6
assert round((50/70)**.75, 3) == .777 and round((50/70)**.454, 3) == .858
print("Realized slope of log clearance against log relative weight", regression.slope)
if '--arithmetic' in sys.argv:
    sys.exit(0)


def run(*args):
    return json.loads(subprocess.check_output(['mantra', *args], text=True))


def close(x, y):
    assert abs(x-y) < .00001, (x, y)


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    weight, two, null = [folder / filename for filename in ('weight.json', 'two.json', 'null.json')]
    subprocess.run([sys.executable, here / 'generate.py', folder], check=True)
    assert json.loads(weight.read_text()) == study and json.loads(two.read_text()) == two_compartments()
    model = oral / 'model.json'
    subprocess.run(['mantra', 'fit', model, weight, '--output', null], check=True)
    fit = json.loads(null.read_text())
    assert fit['converged'] and fit['population_evaluation']['evaluated_subjects'] == 30
    report = run('screen-covariates', model, weight, '--fit-result', null, '--request', here / 'screen.json')
    assert report['objective'] == 'LaplaceContinuous' and report['counts']['confirm']['converged'] == 2
    for result, expected in zip(report['candidates'], [
        ('clearance', 10.272591, 15.584048, 6.771420, .018526, .454044, 5.069511),
        ('volume', 18.622872, 3629.495426, .095554, .757232, .005124, .095460)
    ], strict=True):
        name, u, info, statistic, p, beta, improvement = expected
        assert result['individual_parameter'] == name
        assert result['form']['term']['chart']['kind'] == 'log'
        score = result['score']
        close(score['efficient_score'][0], u)
        close(score['efficient_information'][0][0], info)
        close(score['statistic'], statistic)
        close(result['gate']['adjusted_p_value'], p)
        close(result['confirm']['two_delta_nll'], improvement)
        close(result['confirm']['estimates'][result['coefficients'][0]], beta)
        print(name, result['gate'], result['confirm']['outcome'])

    inputs = [model, two, oral / 'events.json']
    result = run('discriminate', 'apply', *inputs, here / 'compare.json','--joint-pass','direct')['observed']
    assert result['decision'] == 'indeterminate' and result['objective_name'] == 'LaplaceContinuous'
    for name in ('a', 'b'):
        assert result[name]['converged']
        close(result[name]['objective'], -197.329445)
    close(result['b']['estimates']['Q'], 54.648945)
    assert math.isclose(result['b']['estimates']['VP'], 9.2349e-33, rel_tol=.001)

    for request, first in [('compare.json', (0, 0, 20)), ('longer.json', (1, 5, 14))]:
        report = run('discriminate', 'study', *inputs, here / request, '--threads', '4','--joint-pass','direct')
        design, = report['designs']
        assert design['subjects'] == 30 and design['informative_records'] == 180
        for cell in design['cells']:
            counts = cell['counts']
            assert counts['requested'] == counts['run'] == counts['simulated'] == 20
            observed = tuple(cell['rates'][k]['count'] for k in ('prefer_b','indeterminate','failed'))
            if cell['scenario'] == 'one':
                assert observed == first and cell['failures'] == {'fit_not_converged_b': first[2]}
            else:
                assert cell['scenario'] == 'two' and observed == (19, 1, 0)
                interval = cell['rates']['prefer_b']['interval']
                close(interval['lower'], .751267)
                close(interval['upper'], .998735)
            print(request, cell['scenario'], observed)
