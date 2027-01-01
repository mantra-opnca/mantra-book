"""Small independent analyses for the plot gallery. All paths are relative to the exercise."""
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent
MODEL = "oral/model.json oral/events.json"
STEPS = {
    'custom': [],
    'fit': [
        f'mantra fit {MODEL} --threads 1 --output fit.json --bundle run',
        f'mantra fit {MODEL} --threads 1 --bundle dense --output-trace-request individual.json --output-trace-request typical.json',
        f'mantra explore-sensitivity {MODEL} inference/sensitivity.json --fit-report fit.json --output slopes.json',
    ],
    'simulation': [
        f'mantra simulate {MODEL} --fit fit.json --replicates 200 --seed 87 --output sim.json',
        f'mantra vpc {MODEL} --fit fit.json --simulation sim.json --request inference/vpc.json --output check.json',
        f'mantra nca-check {MODEL} --fit fit.json --simulation sim.json --request inference/nca.json --output peaks.json',
    ],
    'draws': [
        f'mantra fit {MODEL} --population-prior advanced/prior.json --optimizer nuts --population-objective bayesian-joint-continuous --sampling-request advanced/sampling.json --output sample.json',
    ],
    'grid': [
        f'mantra geometry {MODEL} --request investigations/path.json --output paths.json',
        f'mantra explore {MODEL} view.json --bundle slice',
        f'mantra explore {MODEL} frames.json --bundle moving',
    ],
    'exposure': [
        f'mantra metrics {MODEL} profiles/continuous.json --output standard.json',
        f'mantra metrics {MODEL} profiles/sampled.json --output alternate.json',
    ],
    'decision': [
        'mantra design planning/decision_oral.model.json planning/decision_oral.events.json planning/pareto.json --output shared.json',
    ],
    'search': [
        'mantra fit frem/base.model.json frem/population.events.json --output baseline.json',
        'mantra search-covariates frem/base.model.json frem/population.events.json --fit-result baseline.json --request frem/search.json --output path.json',
    ],
    'frem': [
        'mantra frem construct frem/base.model.json frem/population.events.json --request frem/frem-construction-request.json --package joint.json',
        'mantra fit joint.json frem/population.events.json --max-iterations 300 --output joint-fit.json',
        'mantra uncertainty joint.json frem/population.events.json --fit-result joint-fit.json --draws 300 --output joint-uncertainty.json',
        'mantra frem report joint.json frem/population.events.json --fit-result joint-fit.json --uncertainty joint-uncertainty.json --request frem/frem-report-request.json --bundle joint-report',
    ],
    'qsp': [
        'mantra qsp fit qsp/model.json qsp/protocol.json qsp/measurements.json qsp/request.json --threads 1 --output calibration.json',
        'mantra qsp simulate qsp/model.json qsp/protocol.json --fit calibration.json --measurements qsp/measurements.json --request qsp/request.json --band-level 0.9 --band-draws 200 --threads 1 --output fitted.json',
    ],
    'project': ['python3 workflow/check.py lesson'],
}
FILES = ['oral/model.json','oral/events.json','inference/sensitivity.json','inference/vpc.json',
         'inference/nca.json','advanced/prior.json','advanced/sampling.json','profiles/continuous.json',
         'profiles/sampled.json','planning/decision_oral.model.json','planning/decision_oral.events.json',
         'planning/pareto.json','investigations/path.json',
         'workflow/check.py','workflow/offline.json']

def execute(folder, command):
    import shlex
    print(command, flush=True)
    import os
    argv=shlex.split(command)
    if argv[0]=='mantra' and os.environ.get('MANTRA_BIN'):
        argv[0]=os.environ['MANTRA_BIN']
    result = subprocess.run(argv, cwd=folder, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(command+'\n'+result.stderr[-1500:]+'\n'+result.stdout[-500:])
    return result.stdout

def inputs(folder):
    folder.mkdir(parents=True, exist_ok=False)
    for name in FILES:
        (folder/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(EXAMPLES/name,folder/name)
    for pattern in ('custom.py','custom.sh','profile.csv','layers.py','panels.py','*.json','frem/*.json','qsp/*.json'):
        for f in HERE.glob(pattern):
            path=folder/f.relative_to(HERE)
            path.parent.mkdir(exist_ok=True)
            shutil.copyfile(f,path)

def prepare(folder, group):
    for cmd in STEPS[group]:
        execute(folder,cmd)

if __name__=='__main__':
    work=Path(sys.argv[1]).resolve()
    inputs(work)
    groups=sys.argv[2:] or list(STEPS)
    if set(groups)-STEPS.keys():
        raise SystemExit('Choose from '+', '.join(STEPS))
    for group in STEPS:
        if group in groups or (group=='fit' and 'simulation' in groups):
            prepare(work,group)
