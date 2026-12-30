"""Run one lesson in a new directory. The source fixtures stay unchanged."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def mantra(folder, *args):
    return subprocess.check_output(['mantra', *args], cwd=folder, text=True)


def reduce(folder):
    model = 'pkpd_emax.model.json'
    protocol = 'pkpd.protocol.json'
    tolerances = ['--generic-ode-rtol', '1e-10', '--generic-ode-atol', '1e-12']
    for dose in ('low', 'high'):
        request = f'pkpd_{dose}_dose.request.json'
        trace = f'{dose}.trace.json'
        limit = f'{dose}.limit.json'
        mantra(folder, 'reduce', 'trace', model, protocol, request, *tolerances, '--output', trace)
        declaration = read(folder/'template.json')
        declaration['trace_sha256'] = hashlib.sha256((folder/trace).read_bytes()).hexdigest()
        save(folder/limit, declaration)
        mantra(folder, 'reduce', 'limit', model, protocol, request, trace, limit,
               *tolerances, '--reduced-package', 'pkpd_linear.model.json',
               '--child', f'{dose}.child.json', '--output', f'{dose}.report.json')


def oral(folder):
    params = read(folder/'truth.model.json')['scientific_model']['parameters']
    p = {entry['id']: entry['value'] for entry in params}
    ke, ka = p['CL']/p['V'], p['Ka']
    mantra(folder, 'simulate', 'truth.model.json', 'study.events.json', '--no-random-effects',
           '--no-residual-noise', '--seed', '1', '--replicates', '1', '--output', 'oracle.json')
    rows = [r for r in read(folder/'oracle.json')['records'] if r['time'] > 0]
    errors = []
    for row in rows:
        if row['subject'] == rows[0]['subject']:
            t = row['time']
            exact = 100*ka/(p['V']*(ka-ke)) * (math.exp(-ke*t)-math.exp(-ka*t))
            errors.append(abs(row['prediction']/exact-1))
    assert len(errors) == 7 and max(errors) < 1e-12
    save(folder/'runs/engine.json', {
        'schema_version': 'mantra.validation.mmf-closed-form/v1',
        'engine_version': mantra(folder, '--version').split()[1],
        'created_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'statement': 'Typical predictions for an oral dose compared with the analytical solution.',
        'records': len(errors), 'max_relative_error': max(errors)})


def mmf(folder):
    docs = ['request.json', 'evidence-plan.json']
    mantra(folder, 'mmf', 'check', *docs, '--output', 'before.json')
    (folder/'runs').mkdir()
    oral(folder)
    commands = [
        'fit final.model.json study.events.json --threads 1 --bundle runs/fit',
        'fit final.model.json redrawn.events.json --threads 1 --bundle runs/recovery',
        'simulate final.model.json study.events.json --fit runs/fit --replicates 200 '
        '--seed 328 --threads 1 --bundle runs/simulation',
        'vpc final.model.json study.events.json --fit runs/fit --simulation runs/simulation '
        '--request vpc-request.json --output runs/vpc.json',
        'fit fixed_absorption.model.json study.events.json --max-iterations 2 '
        '--threads 1 --bundle runs/sensitivity']
    planned = [e.get('command', '') for e in read(folder/docs[1])['evidence']]
    assert ['mantra '+c for c in commands] == [c for c in planned if c.startswith('mantra ')]
    for command in commands:
        mantra(folder, *command.split())
    docs.append('assessment.json')
    mantra(folder, 'mmf', 'check', *docs, '--output', 'result.json')
    receipt = mantra(folder, 'mmf', 'build', *docs, '--output-dir', 'packet')
    (folder/'receipt.json').write_text(receipt)
    digest = hashlib.sha256((folder/'packet/manifest.json').read_bytes()).hexdigest()
    (folder/'manifest.sha256').write_text(digest+'\n')
    report = mantra(folder, 'mmf', 'verify', 'packet', '--expect-digest', digest)
    (folder/'verified.json').write_text(report)


def run(lesson, folder):
    shutil.copytree(ROOT/lesson, folder)
    {'mmf': mmf, 'reduction': reduce}[lesson](folder)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lesson', choices=['mmf', 'reduction'])
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    run(args.lesson, args.destination)
