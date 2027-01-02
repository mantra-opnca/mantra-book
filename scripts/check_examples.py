"""Run the documented examples and optionally update only the numerical check records."""
import json, os, sys, subprocess
from pathlib import Path
from reviews import fingerprint
import release
release.activate()
os.chdir(Path(__file__).resolve().parents[1])
path=Path('reviews.json')
config=json.loads(path.read_text())
version=subprocess.check_output(["mantra","--version"],text=True).strip().replace('mantra ','MANTRA ')
items=json.loads(Path("contents.json").read_text())
appendices_only='--appendices' in sys.argv
subprocess.run([sys.executable,"examples/methods/check.py"],check=True)
subprocess.run([sys.executable,'examples/interfaces/check.py'],check=True)
source=Path(os.environ["MANTRA_SOURCE"])
adapter=os.environ.get("MANTRA_PHARMPY_PYTHON") or source/"adapters/pharmpy/.venv/bin/python"
have_adapter=bool(os.environ.get("MANTRA_PHARMPY_PYTHON")) or Path(adapter).is_file()
if have_adapter:
    subprocess.run([str(adapter),'examples/adapter/study.py'],check=True)
else:
    print("PharmPy unavailable. Leaving the example records for H and I unchanged.")
    subprocess.run([sys.executable,'examples/adapter/study.py','--offline'],check=True)
subprocess.run([sys.executable,'scripts/method_sources.py',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
subprocess.run([sys.executable,'examples/language/release_study.py'], check=True)
import language_atlas
language_atlas.verify(os.environ.get('MANTRA_BIN','mantra'),source if source.is_dir() else None)
subprocess.run([sys.executable,'examples/plots/check.py',*(['--source',str(source)] if source.is_dir() else [])],check=True)
if not appendices_only:
    subprocess.run([sys.executable,'examples/shape/check.py',
                    *(['--source',str(source)] if source.is_dir() else [])],check=True)
    subprocess.run([sys.executable,'examples/shape/figures.py'],check=True)
    subprocess.run([sys.executable,'examples/shape/occasion/study.py',
                    *(['--source',str(source)] if source.is_dir() else [])],check=True)
    subprocess.run([sys.executable,'examples/shape/occasion/figures.py'],check=True)
    subprocess.run([sys.executable,'examples/worked/run.py','--check'],check=True)
    subprocess.run([sys.executable,'examples/worked/figures.py'],check=True)
    subprocess.run([sys.executable,'examples/joint/results.py','--run'],check=True)
    for lesson in ('authoring','events'):
        subprocess.run([sys.executable,f'examples/{lesson}/check.py'],check=True)
    subprocess.run([sys.executable,'examples/evidence/check.py',
                *(['--source',str(source)] if source.is_dir() else [])],check=True)
    subprocess.run([sys.executable,'examples/pbpk/check.py',
                    *(['--source',str(source)] if source.is_dir() else [])],check=True)
    subprocess.run([sys.executable,'examples/advanced/forecast.py'],check=True)
    subprocess.run([sys.executable,'examples/applications/causal/check_dynamic.py'],check=True)
    subprocess.run([sys.executable,'examples/illustrations/figures.py'],check=True)
    subprocess.run([sys.executable,'examples/neural/check.py'],check=True)
    subprocess.run([sys.executable,'examples/workflow/threads.py','--repeats','1'],check=True)
    subprocess.run([sys.executable,'scripts/check_practice.py'],check=True)
    subprocess.run([sys.executable,'examples/variability/check.py'],check=True)
    subprocess.run([sys.executable,'examples/planning/check.py'],check=True)
    subprocess.run([sys.executable,'examples/optimization/check.py'],check=True)
    for check in ('check_oral','check_alternatives','visits','restore','evidence'):
        subprocess.run([sys.executable,f'examples/comparisons/{check}.py'],check=True)
    subprocess.run([sys.executable,'examples/longitudinal/check.py'],check=True)
    subprocess.run([sys.executable,'examples/geometry/check.py'],check=True)
    subprocess.run([sys.executable,'examples/investigations/check.py'],check=True)
    subprocess.run([sys.executable,'examples/investigations/evidence.py'],check=True)
    subprocess.run([sys.executable,'examples/investigations/figures.py'],check=True)
for directory, keys in [
    ('appendices',[item['key'] for item in items if item['part']=='Appendices' and item['key']!='model-library']),
    ('oral',['introduction']),
    ('records',['study-data']),
    ('language',['model-language']),
    ('profiles',['structural-models','random-effects','observation-models','simulation']),
    ('estimation',['marginal-likelihood','optimization','staged-estimation','convergence']),
    ('inference',['identifiability','uncertainty','diagnostics']),
    ('selection',['covariates','model-selection']),
    ('advanced',['bayesian-inference', 'monte-carlo', 'nonparametric', 'variational', 'high-dimensional']),
    ('applications',['joint-models', 'systems-pharmacology', 'experimental-design', 'dose-selection', 'causal-inference', 'bioequivalence']),
    ('aggregate',['aggregate-data']),
    ('workflow',['projects', 'execution', 'figures']),
]:
    if appendices_only and directory!='appendices':
        continue
    subprocess.run([sys.executable,'examples/'+directory+'/check.py'],check=True)
    for key in keys:
        if not have_adapter and key in ('interfaces','interchange'):
            continue
        entry = dict(digest=fingerprint(key))
        if key in {
                'migration','notation','technical-reading','cases'}:
            entry['kind'] = 'arithmetic'
        else:
            entry['version'] = version
        config["examples"][key] = entry
config["examples"]["plotting"]=dict(digest=fingerprint('plotting'),version=version)
if '--record' in sys.argv:
    path.write_text(json.dumps(config,indent=2)+'\n')
