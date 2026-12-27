"""Chapter 29. Time complete commands and compare scientific fields exactly."""
import argparse
import json
from pathlib import Path
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter

examples = Path(__file__).resolve().parents[1]
study = [examples/'oral/model.json', examples/'oral/events.json']
cases = {
    'rtr': ['fit', *study, '--optimizer', 'rtr', '--max-iterations', '100'],
    'lbfgs': ['fit', *study, '--optimizer', 'lbfgs', '--max-iterations', '100'],
    'simulate': ['simulate', *study, '--seed', '178', '--replicates', '20'],
    'gibbs': ['fit', *study, '--optimizer', 'metropolis-gibbs',
              '--population-objective', 'bayesian-joint-continuous',
              '--population-prior', examples/'advanced/prior.json',
              '--sampling-request', examples/'advanced/sampling.json'],
}


def scientific_fields(name, result, threads):
    """Preserve list order, diagnostics, failures and every scientific number."""
    if name == 'simulate':
        recorded = result['provenance'].pop('threads')
        assert recorded == threads and len(result['records']) == 3600
    elif name == 'gibbs':
        elapsed = result['header']['cost'].pop('wall_seconds')
        sample = result['payload']['result']
        assert elapsed >= 0 and not sample['qualification']['qualified']
        assert len(sample['draws']) == 200 and sample['counts']['chains'] == 2
    else:
        recorded = result['uncertainty']['runtime_policy'].pop('num_threads')
        assert recorded == threads and result['converged']
        assert len(result['iterations']) == {'rtr': 17, 'lbfgs': 32}[name]
    # Canonical JSON keeps signed zeros and list order. No rounding or tolerance.
    return json.dumps(result, sort_keys=True, allow_nan=False)


def verify_study(source):
    reports = source/'validation/parallel/reports'
    study = json.loads((reports/'parallel_scaling_report.json').read_text())
    rows = study['scaling_sweep']
    assert [r['threads'] for r in rows] == [1, 2, 4, 8, 14]
    for r, numbers in zip(rows, [(66,534,1.00), (40,306,1.75), (19,152,3.52),
                                 (10,81,6.61), (9,63,8.49)]):
        assert r['objective_diff_from_single_thread'] == 0 and r['closure_bitwise_agreement']
        assert r['closure_report_matches_numbers'] and r['closure_report_record_entries'] == 56401
        assert r['repetitions'] == 3
        times = [median(r[k+'_time_samples_s']) for k in ('evaluation','closure')]
        assert (*[round(t*1000) for t in times],round(rows[0]['closure_time_s']/times[1],2)) == numbers
    for r in study['optimizer_scaling']:
        assert r['bitwise_agreement'] and r['objective_absolute_diff'] == 0
    assert len(study['optimizer_scaling']) == 24
    speed = {r['optimizer']:round(r['parallel_speedup'],2) for r in study['optimizer_scaling']}
    for k, value in [('rtr',7.11),('lbfgs',6.95),('nuts',8.64),('metropolis-gibbs',7.52)]:
        assert speed[k] == value
    elapsed = {r['optimizer']:round(r['parallel_wall_clock_s'],3) for r in study['optimizer_scaling']}
    assert elapsed['nuts'] == 7.025 and elapsed['metropolis-gibbs'] == .196
    fit = json.loads((reports/'parallel_verification_summary.json').read_text())['amdahl_fit']
    assert round(fit['serial_time_s'],3) == .026
    assert round(fit['parallel_time_s'],3) == .517


def run(counts, repeats):
    with TemporaryDirectory() as folder:
        output = Path(folder)/'output.json'
        print('method  threads  median_seconds  speedup  efficiency')
        for name, command in cases.items():
            timings = {n: [] for n in counts}
            reference = None
            for i in range(repeats):
                for n in (counts if i % 2 == 0 else counts[::-1]):
                    output.unlink(missing_ok=True)
                    args = ['mantra', *command, '--threads', str(n), '--output', output]
                    start = perf_counter()
                    subprocess.run(args, check=True, stdout=subprocess.DEVNULL)
                    timings[n].append(perf_counter()-start)
                    data = scientific_fields(name, json.loads(output.read_text()), n)
                    if reference is None:
                        reference = data
                    if reference != data:
                        raise ValueError(f'{name} changed at {n} threads on repetition {i+1}')
            for n in counts:
                elapsed = median(timings[n])
                speedup = median(timings[1])/elapsed
                print(f'{name:8} {n:3} {elapsed:14.5f} {speedup:10.2f} {speedup/n:10.1%}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--threads', type=int, nargs='+', default=[1,2,4,8])
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--source', type=Path, help='Also verify the cited scaling study')
    args = parser.parse_args()
    if (args.threads[0] != 1 or min(args.threads) < 1 or args.repeats < 1
            or len(args.threads) != len(set(args.threads))):
        parser.error('Start with one thread, use distinct positive counts and at least one repeat.')
    if args.source:
        verify_study(args.source)
    run(args.threads,args.repeats)
