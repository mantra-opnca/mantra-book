"""Exercise model edits, Lua expansion and a direct site in a temporary directory."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

here = Path(__file__).resolve().parent
oral = here.parent/'oral'

def exercise(work):
    def read(name):
        return json.loads((work/name).read_text())

    def run(*args, refuse=None):
        cmd = ['mantra', *args]
        r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=60)
        if refuse:
            assert r.returncode and refuse.lower() in r.stderr.lower(), (cmd,r.stderr)
            return
        assert not r.returncode, (cmd,r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else None

    shutil.copy(oral/'events.json',work)
    new = run('model','new','blank.json','--id','single-oral-dose')
    assert {m['code'] for m in new['status']['missing']} == {'no_component','no_endpoint'}
    run('model','explain','component','one_compartment_linear')
    apply = ['model','apply','blank.json','--op','@'+str(here/'oral.json'),
             '--require','compiles','--output','built.json']
    run(*apply,'--dry-run')
    assert not (work/'built.json').exists()
    built = run(*apply)
    original = run('model','check',oral/'model.json')
    review = run('model','review','built.json','--events','events.json','--evaluate')
    assert built['semantic_hash'] == review['semantic_hash'] == original['semantic_hash']
    row = review['data']['evaluation']['first_records'][2]
    assert row['time']==2 and round(row['prediction'],3)==2.425
    run('model','add-effect','built.json','VOL_eta','--block','between','--sd','0.2',
        '--output','effect.json')
    direct = run('model','set-expression','effect.json','volume','--expression','V * exp(VOL_eta)',
                 '--require','compiles','--output','manual.json')
    subprocess.run([sys.executable,here/'prepare.py'],cwd=work,check=True)
    expand = ['model','expand','source.json','--output','expanded.json','--report','expansion.json']
    run(*expand)
    report = read('expansion.json')
    assert direct['semantic_hash']==report['model']['semantic_hash']!=built['semantic_hash']
    assert read('manual.json')==read('expanded.json')
    block = read('expanded.json')['scientific_model']['random_effects'][0]
    assert block['effects']==['etaCL','VOL_eta'] and round(block['covariance'][1][1],4)==0.04
    simulate = ['simulate','expanded.json','events.json','--threads','1','--seed','71',
                '--replicates','2','--bundle']
    run(*simulate,'local','--model-source','source.json')
    assert run('verify-bundle','local')['valid']
    assert run('model','expand','local/authoring/source.json','--output','replay.json')['model']==report['model']
    wrong = read('source.json')
    wrong['calls'][0]['arguments']['sd']['unit']='L'
    (work/'wrong.json').write_text(json.dumps(wrong))
    run('model','expand','wrong.json','--output','refused.json',refuse='argument is never converted')
    assert not (work/'refused.json').exists()

    subprocess.run([sys.executable,here/'site.py'],cwd=work,check=True)
    assert run('site','check','site.lua')['usable']
    jobs = ['--jobs-root','jobs']
    receipt = run('job','submit','--profile','site.lua',*jobs,'--',*simulate,'retrieved')
    job = receipt['request']['job_id']
    for _ in range(100):
        time.sleep(.15)
        status = run('job','sync',*jobs,job)
        if status['state'] in ('completed','failed','cancelled'):
            break
    assert status['state']=='completed',status
    assert read(f'jobs/{job}/remote.json')['resources']['cpus']==1
    run('job','retrieve',*jobs,job)
    assert run('verify-bundle','retrieved')['valid']
    assert (work/'local/simulation.json').read_bytes()==(work/'retrieved/simulation.json').read_bytes()
    print('Oral model rebuilt, Lua and direct edits agree, staged simulation matches local run.')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        exercise(Path(tmp))
