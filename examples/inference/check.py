"""Reproduce the examples in Chapters 12–14. Arithmetic checks use Python alone."""
import json
import math
from pathlib import Path
from statistics import mean, median
import subprocess
import sys
from tempfile import TemporaryDirectory
from predictive import summarize
from profile_checks import check_profiles

here = Path(__file__).resolve().parent
model = here.parent / 'oral/model.json'
events = here.parent / 'oral/events.json'
study = json.loads(events.read_text())
records = study['records']
rows = json.loads((here / 'percentiles.json').read_text())


def close(x, y, tolerance=1e-6):
    assert abs(x - y) < tolerance, (x, y)


def concentration(t, cl, v, ka):
    k = cl / v
    return 100 * ka / v * (math.exp(-k*t) - math.exp(-ka*t)) / (ka-k)


def derivative(t, i, h=1e-5):
    def at(step):
        p = [4, 30, 1]
        p[i] *= math.exp(step)
        return concentration(t, *p)
    return (at(h) - at(-h)) / (2*h)


sensitivities = {0.5: [-.045, -1.220, .972], 2: [-.412, -2.013, .668],
                 8: [-1.208, -.114, -.193], 12: [-1.123, .346, -.119]}
for t, row in sensitivities.items():
    close(concentration(t, 4, 30, 1), concentration(t, 4, 4, 4/30))
    for i, value in enumerate(row):
        close(derivative(t, i), value, .0005)
close(30 * sum(derivative(8, j)**2 for j in range(3)) / .08**2, 7081.26969, .0001)
for t, p, observed, low, mid, high in rows:
    y = sorted(r['value'] for r in records if r['kind'] == 'observation' and r['time'] == t)
    j, f = divmod((len(y) - 1) * p, 1)
    close(y[int(j)] * (1-f) + y[int(j)+1] * f, observed)
    assert low <= observed <= high
close(.204 / math.sqrt(30), .0372, .00005)
close(5.054 * .03762, .190, .0005)
if '--arithmetic' in sys.argv:
    sys.exit(0)


def run(*args):
    return json.loads(subprocess.check_output(['mantra', *args], text=True))


def design(path, rank, eigenvalues):
    result = run('identifiability', model, path, '--request', here / 'design.json')
    assert result['operator']['kind'] == 'individual_expected_fim_at_eta_zero'
    point, = result['points']
    assert point['spectrum']['numerical_rank'] == rank
    for x, y in zip(point['spectrum']['eigenvalues'], eigenvalues, strict=True):
        close(x, y, 1e-4)
    print(result['state'], point['spectrum']['eigenvalues'])


def fit_to(path, name, *args):
    subprocess.run(['mantra', 'fit', model, events, '--threads', '1', *args,
                    '--output', path], check=True)
    result = json.loads(path.read_text())
    population = result['population_evaluation']
    assert result['converged'] and population['objective_name'] == name
    assert population['evaluated_subjects'] == 30 and population['failed_subjects'] == 0
    return result


with TemporaryDirectory() as temp:
    directory = Path(temp)
    spectrum = [61223.962652, 16355.963636, 2186.252582]
    design(events, 3, spectrum)
    for name, subset, rank, eigenvalues in [
        ('five', [r for r in records if r['subject'] in {'P01','P02','P03','P04','P05'}],
         3, [x/6 for x in spectrum]),
        ('single', [r for r in records if r['kind'] == 'dose' or r['time'] == 8],
         1, [7081.269694, 0, 0]),
    ]:
        path = directory / (name + '.json')
        path.write_text(json.dumps(dict(study, records=subset)))
        design(path, rank, eigenvalues)

    fit = directory / 'fit.json'
    fitted = fit_to(fit, 'LaplaceContinuous')
    grid = fit_to(directory / 'grid.json', 'AdaptiveGaussHermiteContinuous', '--agq-nodes', '7')
    close(fitted['model']['parameters'][0]['value'], 5.0541753, 5e-8)
    close(grid['model']['parameters'][0]['value'], 5.0541744, 5e-8)
    totals = run('laplace-adequacy', model, events, '--fit', fit, '--agq-nodes', '7')['totals']
    assert totals['evaluated_subjects'] == totals['measured']['grid_evaluated_subjects'] == 30
    close(totals['predicted_log_marginal_gain'], .0039970, 5e-8)
    close(totals['measured']['measured_log_marginal_gain'], .0039969, 5e-8)

    u = run('uncertainty', model, events, '--fit-result', fit, '--draws', '200', '--d-ofv')
    assert u['qualification']['qualified'] and u['counts']['successful'] == 200
    assert u['metric_spectrum']['positive'] == 5 and u['metric_spectrum']['effective_relative_ridge'] == 0
    cl = u['parameter_summaries'][0]
    close(cl['coordinate']['standard_deviation'], .037620)
    close(cl['natural']['standard_deviation'], .190138)
    close(u['draws'][0]['d_ofv'], 3.671374)
    check = u['qualification']['d_ofv']
    assert check['below_fitted_objective'] == 0 and check['degrees_of_freedom'] == 5
    close(check['maximum_chi_square_cdf_excess_over_empirical'], .070872)
    close(check['one_sided_dkw_allowance'], .107298)
    sir = run('sir', model, events, '--fit-result', fit, '--threads', '1')
    assert sir['candidate_counts']['successful'] == 2000
    assert sir['iterations'][-1]['distinct_resampled_candidates'] == 293
    assert sir['uncertainty']['counts']['successful'] == 400
    limits = sir['uncertainty']['parameter_summaries'][0]['natural']['quantiles']
    close(limits[0]['value'], 4.739199)
    close(limits[-1]['value'], 5.463168)
    print('Observed curvature, dOFV and SIR reproduced')

    d = fitted['diagnostics']
    residuals = d['residuals']
    assert len(residuals) == 180
    example, = [r for r in residuals if r['subject'] == 'P01' and r['time'] == 8]
    for key, value in dict(pred=.926619, ipred=1.109636, iwres=-.663942, ires=-.037801).items():
        close(example[key], value)
    close(d['eta_shrinkage'][0]['sd_shrinkage_percent'], -.918273)
    close(d['epsilon_shrinkage']['sd_shrinkage_percent'], 8.364118)
    by_time = {t: {r['subject']: r['ires'] for r in residuals if r['time'] == t} for t in (4, 12)}
    for t, count, average in [(4, 21, .015915), (12, 12, -.018028)]:
        values = by_time[t].values()
        assert sum(x > 0 for x in values) == count
        close(mean(values), average)
    assert sum(x > 0 and by_time[12][i] < 0 for i, x in by_time[4].items()) == 13

    sim = directory / 'sim.json'
    subprocess.run(['mantra', 'simulate', model, events, '--fit', fit, '--replicates', '200',
                    '--seed', '87', '--output', sim], check=True)
    options = [model, events, '--fit', fit, '--simulation', sim, '--request']
    assert summarize(run('vpc', *options, here / 'vpc.json')) == rows
    # Pool two visits in time, retaining the same simulated studies.
    for request,observed,limits in [
        ('bins',[.686500,1.592806,2.288544],[(.6143,.8171),(1.3408,1.6266),(2.1709,2.3917)]),
        ('corrected',[1.107519,1.449129,1.897839],[(.9562,1.2573),(1.3926,1.5840),(1.7429,2.0589)])]:
        report=run('vpc',*options,here/(request+'.json'))
        middle=report['strata'][0]['bins'][1]
        assert middle['records']==60 and middle['simulated_absent']==0
        for i,(lower,upper) in enumerate(limits):
            close(middle['observed'][i]['value'],observed[i])
            sim_q=middle['simulated'][i]
            assert sim_q['defined_replicates']==200
            close(sim_q['lower'],lower,.00005)
            close(sim_q['upper'],upper,.00005)
    peaks_path = directory / 'peaks.json'
    profiles_path = directory / 'profiles.json'
    for command, request, output in [('nca-check', 'nca.json', peaks_path),
                                     ('vpc', 'profiles.json', profiles_path)]:
        subprocess.run(['mantra', command, *options, here / request, '--output', output], check=True)
    check_profiles(sim, peaks_path, profiles_path, rows)
    nca = json.loads(peaks_path.read_text())
    assert nca['absent_simulated_profiles'] == 0
    peaks = [max((r for r in residuals if r['subject'] == profile['subject']),
                 key=lambda r: r['observation']) for profile in nca['profiles']]
    assert [p['time'] for p in peaks].count(2) == 27 and [p['time'] for p in peaks].count(1) == 3
    close(median(p['observation'] for p in peaks), 2.839466)
    cmax, tmax = nca['metrics']
    for result in (cmax, tmax):
        assert result['observed_estimable'] == 30 and result['simulated_estimable_range'] == [30, 30]
    assert tmax['simulated'][0]['replicate_values'] == [2] * 200
    close(cmax['simulated'][0]['lower'], 2.764599)
    close(cmax['simulated'][0]['upper'], 2.892881)
    print('Residuals, 200 predictive checks and 6,000 simulated profiles reproduced')
