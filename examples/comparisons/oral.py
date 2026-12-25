"""Controlled changes to the oral study. Write every generated input and fit to a fresh directory."""
from tempfile import TemporaryDirectory
import json
from copy import deepcopy
from pathlib import Path
import subprocess
import sys

examples = Path(__file__).resolve().parents[1]
model = examples/'oral/model.json'
data = json.loads((examples/'oral/events.json').read_text())


def run(folder):
    def write(name, value):
        path = folder/(name+'.json')
        path.write_text(json.dumps(value, indent=2)+'\n')
        return path

    def command(name, *args):
        path = folder/(name+'.json')
        subprocess.run(['mantra', *args, *([] if args[0]=='evaluate-population' else ['--threads','1']), '--output', path], check=True)
        return json.loads(path.read_text())

    fits = {}
    for key in ['full','early','late','spread','dose','sample','short','seven','twice']:
        work = deepcopy(data)
        rows = work['records']
        if key in ('early','late','spread'):
            times = dict(early=[.5,1,2],late=[4,8,12],spread=[.5,2,8])[key]
            work['records'] = [r for r in rows if r['kind']=='dose' or r['time'] in times]
        if key=='dose':
            rows[0]['amount'] = 1000
        if key=='sample':
            assert rows[5]['subject']=='P01' and rows[5]['time']==8
            rows[5]['value'] += .5
        if key=='twice':
            for r in rows:
                if r['kind']=='dose':
                    r['amount'] *= 2
        events = write(key,work)
        flags = {'short':['--max-iterations','2'], 'seven':['--agq-nodes','7']}.get(key,[])
        result = command(key+'-fit','fit',model,events,*flags)
        assert result['converged'] == (key!='short')
        pe = result['population_evaluation']
        assert pe['total_subjects']==30 and pe['failed_subjects']==0
        fits[key] = result

    scaled = json.loads(model.read_text())
    for par in scaled['scientific_model']['parameters']:
        if par['id'] in ('CL','V'):
            par['value'] *= 2
    command('scaled-fit','fit',write('scaled',scaled),folder/'twice.json')
    command('reference-predictions','simulate',model,folder/'full.json')
    pipeline = command('pipeline','fit-pipeline',model,folder/'full.json',examples/'estimation/pipeline.json')
    assert pipeline['authoritative_stage']=='marginal'
    for stage in pipeline['stages']:
        header = stage['outcome']['result']['header']
        assert header['converged']
        target = json.loads(model.read_text())
        target['scientific_model'] = header['model']
        name = header['objective_name']
        p = write(name,target)
        command(name+'-evaluation','evaluate-population',p,folder/'full.json')
    for law in ['full','seven']:
        package = json.loads(model.read_text())
        package['scientific_model'] = fits[law]['model']
        p = write(law+'-estimate',package)
        for suffix, flags in [('laplace',[]),('agq',['--agq-nodes','7'])]:
            command(law+'-'+suffix,'evaluate-population',p,folder/'full.json',*flags)
    for key in ['full','twice']:
        command(key+'-sim','simulate',model,folder/(key+'.json'),'--seed','178','--replicates','2')
    repeated = deepcopy(data)
    second = dict(repeated['records'][0],time=4,order=1,source_row=210)
    repeated['records'][4]['order'] = 0
    repeated['records'].insert(5,second)
    command('repeat-predictions','simulate',model,write('repeat',repeated))
    return fits


if __name__=='__main__':
    if len(sys.argv)>1:
        out = Path(sys.argv[1])
        out.mkdir(parents=True)
        run(out)
    else:
        with TemporaryDirectory() as tmp:
            run(Path(tmp))
