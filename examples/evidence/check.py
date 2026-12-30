"""Compare fresh CLI output and the population research study with the published values."""
import argparse
import ast
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

from run import ROOT, read, save, run


def population(source):
    validation = source/'validation'
    for kind, layer in [('reduction', 'model_reduction'), ('mmf', 'mmf')]:
        for path in (ROOT/kind).glob('*.json'):
            if path.name == 'template.json':
                nodes = ast.parse((validation/'scripts/model_reduction.py').read_text()).body
                definition, = [n for n in nodes if isinstance(n, ast.Assign)
                               and getattr(n.targets[0], 'id', '') == 'PKPD_LIMIT']
                assert ast.literal_eval(definition.value) == read(path)
            else:
                assert path.read_bytes() == (validation/layer/'fixtures'/path.name).read_bytes(), path
    revisions = read(validation/'mmf/reports/mmf_example.json')['later_assessments']
    assert [len(row['invalidated']) for row in revisions] == [0, 1, 12, 10, 12, 13]
    folder = validation/'nlme_model_reduction'
    report = read(folder/'reports/nlme_model_reduction.json')
    assert report['mode'] == 'full'
    cases = report['cases']
    square = cases['eta_squared']
    assert all(b['outcome'] == 'rank_deficient_anchor' for b in square['branches'])
    example = square['limits']['no_effect']['contexts']['design']
    assert example['status'] == 'accepted' and example['templates'][0]['kl'] < 1e-25
    pk = cases['two_compartment']['limits']
    gates = read(folder/'fixtures/protocol.json')['cases']['two_compartment']['gates']
    assert [gates[k] for k in ('max_kl', 'max_mean_error', 'max_log_sd_ratio',
                               'max_correlation_error')] == [0.02, 0.1, 0.1, 0.1]
    summary = {}
    for name, context in pk['no_distribution']['contexts'].items():
        rows = context['templates']
        assert len(rows) == context['requested'] == 2
        assert context['status'] == {'matched':'accepted', 'stress':'rejected'}[name]
        assert pk['no_volume_variability']['contexts'][name]['status'] == 'rejected'
        summary[name] = {k: float('%.3g' % max(t[k] for t in rows))
                         for k in ('kl', 'mean_error', 'log_sd_ratio', 'correlation_error')}
    summary['square'] = {k: float('%.3g' % square['marginal'][k])
                         for k in ('divergence_of_no_effect', 'matched_gaussian_divergence',
                                   'tail_beyond_3_sd', 'matched_gaussian_tail')}
    return summary


def deterministic(folder):
    summary = {}
    for case in ('low', 'high'):
        report = read(folder/f'{case}.report.json')
        trace = read(folder/f'{case}.trace.json')
        assert {b['sign']: b['outcome'] for b in trace['branches']} == dict.fromkeys(
            ('plus', 'minus'), 'boundary_candidate')
        plus, = [branch for branch in trace['branches'] if branch['sign']=='plus']
        loads = {row['label']:row['weakest_load'] for row in plus['boundary']['loads']}
        assert all(round(loads[key], 4) == 0.7071 for key in ('log_EMAX', 'log_EC50'))
        assert report['branch'] == 'plus' and report['approach']['converges']
        assert report['calibration']['converged']
        assert report['qualification']['status'] == ('accepted' if case == 'low' else 'rejected')
        assert (folder/f'{case}.child.json').exists() == (case == 'low')
        p = {r['name']: r['value'] for r in report['calibration']['estimates']}
        assert abs(p['S']-0.094) < 1e-5
        rows = report['validation']['rows']
        assert len(rows) == 4
        for r in rows:
            dose = 5 if case == 'low' else 400
            t = r['time']
            a = dose/10 * math.exp(-0.1*t)
            b = dose/p['V'] * math.exp(-p['CL']/p['V']*t)
            if r['endpoint'] == 'EFFECT':
                a, b = 1+2*a/(20+a), p['E0']+p['S']*b
            assert abs(a-r['full']) < 1e-7 and abs(b-r['child']) < 1e-7
            assert (r['status'] == 'passed') == (abs(a-b) <= 0.03)
        summary[case] = [[r['time'], round(r['full'], 7), round(r['child'], 7)]
                         for r in rows if r['endpoint'] == 'EFFECT']
    return summary


def assessment(folder):
    assert read(folder/'before.json')['result']['counts']['not_run'] == 13
    result = read(folder/'result.json')['result']
    assert result['counts'] == dict(criteria=13, met=9, not_met=1, indeterminate=2, not_run=1)
    uses = {r['candidate_use']:r['standing'] for r in result['applicability']}
    assert uses == {'adult-75-mg':'within_declared_context', 'child-infusion':'unsupported_outside_context'}
    assert any(r['dimension']=='dose amount' and r['fit']=='outside' for r in result['context_support'])
    rows = {r['criterion']:r for r in result['criteria']}
    assert [f['code'] for f in rows['clearance-sensitivity']['findings']] == ['fit_not_converged']
    assert {f['code'] for f in rows['vpc-coverage']['findings']} == {
        'undefined_check_cells', 'provenance_not_recorded'}
    verified = read(folder/'verified.json')
    assert verified['valid'] and verified['claims_sha256'] == result['claims_sha256']
    assert (verified['files_checked'], verified['files_withheld']) == (41, 6)
    assert verified['taken_as_recorded'] == ['evidence simulation']
    assert subprocess.run(['mantra', 'mmf', 'verify', 'packet', '--expect-digest', '0'*64],
                          cwd=folder, capture_output=True).returncode == 1
    return {'outcomes':{k:r['outcome'] for k,r in rows.items()},
            'values':{k:round(rows[k]['observed']['value'], 3)
                      for k in ('clearance-precision','absorption-shrinkage','clearance-sensitivity')}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--record', action='store_true')
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    target = ROOT/'results.json'
    if args.record:
        assert args.source and not args.offline
        expected = {}
    else:
        expected = read(target)
    observed = {}
    if args.source:
        observed['population'] = population(args.source)
    if not args.offline:
        with TemporaryDirectory() as tmp:
            for name, check in [('reduction', deterministic), ('mmf', assessment)]:
                folder = Path(tmp)/name
                run(name, folder)
                observed[name] = check(folder)
    if args.record:
        save(target, observed)
    else:
        for key, values in observed.items():
            assert expected[key] == values, (key, values)
        subprocess.run([sys.executable, ROOT/'figures.py'], check=True)
