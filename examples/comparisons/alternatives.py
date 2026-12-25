"""Reproduce the estimation and prediction comparisons in Chapters 14 to 20."""
import json
import math
from pathlib import Path
import subprocess
import sys

examples = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(examples/'advanced'))
sys.path.insert(0,str(examples/'longitudinal'))
from groups import inputs
import study

model, data = [examples/'oral'/name for name in ('model.json','events.json')]
read = lambda path: json.loads(path.read_text())


def run(folder):
    def write(name,obj):
        path = folder/(name+'.json')
        path.write_text(json.dumps(obj,indent=2)+'\n')
        return path

    def cmd(name, *args):
        path = folder/(name+'.json')
        subprocess.run(['mantra', *args, '--output',path],check=True)
        return read(path)

    package, train, test = inputs()
    design = write('train',train)
    held = write('held',test)
    both = write('both',package)
    weight = read(both)
    sm = weight['scientific_model']
    assert sm['parameters'].pop()['id']=='b_SIZE'
    sm['individual_parameters'][0]['expression']['args'].pop()
    wt = write('weight',weight)
    density = write('predict',dict(schema_version='mantra.held-out-density-request/v1alpha1',
        seed=1501,effect_draws=4096,proposal=dict(kind='student_t',degrees_of_freedom=4),
        minimum_effective_sample_size=100))
    for name,source in [('null',model),('weight',wt)]:
        fit = cmd(name+'-fit','fit',source,design,'--threads','1')
        assert fit['converged']
        cmd(name+'-density','held-out-density',source,held,'--request',density,
            '--fit-result',folder/(name+'-fit.json'))
    for ref in [50,70]:
        request = read(examples/'selection/screen.json')
        for candidate in request['candidates']:
            candidate['forms'][0]['reference'] = ref
        cmd('screen'+str(ref),'screen-covariates',model,design,'--fit-result',folder/'null-fit.json',
            '--request',write('reference'+str(ref),request))

    for gsd in (1.05,1.2,2):
        prior = read(examples/'advanced/prior.json')
        assert prior['factors'][0]['parameter']=='CL'
        prior['factors'][0]['family']['gsd']=gsd
        cmd('map'+str(gsd),'fit',model,data,'--population-prior',write('prior'+str(gsd),prior))

    for n in (256,1024,4096):
        request = read(examples/'advanced/is.json')
        request['draws'] = n
        cmd('sample'+str(n),'fit',model,data,'--optimizer','importance-sampling',
            '--population-objective','importance-sampling-continuous',
            '--importance-request',write('is'+str(n),request))

    for n in (4,16,64):
        request = read(examples/'advanced/vi.json')
        request['draws'] = n
        fit = cmd('vi'+str(n),'fit',model,data,'--optimizer','variational',
            '--population-objective','gaussian-variational-bound','--threads','1',
            '--variational-request',write('train'+str(n),request))['payload']['result']
        fitted = dict(read(model),scientific_model=fit['model'])
        cmd('score'+str(n),'fit',write('estimate'+str(n),fitted),data,
            '--optimizer','importance-sampling','--population-objective','importance-sampling-continuous',
            '--importance-request',examples/'advanced/is.json')

    for penalty in (.1,1,5,15,30):
        request = read(examples/'advanced/penalty.json')
        request['lambda'] = penalty
        cmd('lasso'+str(penalty),'fit',both,design,'--optimizer','group-lasso',
            '--group-lasso-request',write('penalty'+str(penalty),request))


def histories():
    points = read(examples/'longitudinal/points.json')
    params = points['parameters']
    dist = study.distribution(points['adapted'],params)
    for times in [(),(.5,),(.5,1,2,4),(.5,1,2,4,8)]:
        weights, score = study.update(dist,{t:study.profiles['P25'][t] for t in times},params['SD'])
        m = sum(cl*p for cl,p,_ in weights)
        sd = math.sqrt(sum((cl-m)**2*p for cl,p,_ in weights))
        yield len(times),m,sd,max(p for _,p,_ in weights),1/sum(p*p for _,p,_ in weights)


if __name__=='__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True)
    run(folder)
    for row in histories():
        print(*row)
