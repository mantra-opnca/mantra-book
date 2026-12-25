"""Study of new participants, with the population fit frozen before prediction."""
from pathlib import Path
from math import exp, log, sqrt, pi, fsum, expm1
import json
import hashlib
import subprocess
import sys

here = Path(__file__).resolve().parent
oral = here.parent / 'oral'
grid = here.parent / 'advanced/grid.json'
load = lambda p: json.loads(p.read_text())
events = load(oral/'events.json')
times = (.5,1,2,4,8,12)
people = sorted({r['subject'] for r in events['records']})
train, test = people[:24], people[24:]
profiles = {i: {r['time']:r['value'] for r in events['records']
                if r['subject']==i and r['kind']=='observation'} for i in people}
assert len(test)==6 and all(list(y)==list(times) for y in profiles.values())


def save(p, obj):
    with p.open('x') as output:
        output.write(json.dumps(obj,indent=2)+'\n')


def run(folder):
    folder.mkdir()
    def mantra(*args, name):
        path = folder/(name+'.json')
        subprocess.run(['mantra',*args,'--output',path],cwd=folder,check=True)
        return load(path)

    def npag(model, data, label):
        doc = mantra('fit',model,data,'--optimizer','npag','--population-objective',
                     'discrete-mixing-continuous','--support-request',grid,name=label)
        result = doc['payload']['result']
        assert not result['failed_points'] and not result['probes']['failed']
        assert len(result['subjects'])==(30 if label=='original' else 24)
        return [[s['eta'][0],s['weight']] for s in result['support']]

    original = npag(oral/'model.json',oral/'events.json','original')
    digest = 'sha256:'+hashlib.sha256((folder/'original.json').read_bytes()).hexdigest()
    for label,prob in [('fixed',0),('mobile',.05)]:
        save(folder/(label+'-request.json'),dict(schema_version='mantra.imm-request/v1alpha1',
             transition=dict(kind='stay_or_jump',p_jump=prob),update_grid='each_observation',
             support_digest=digest))
        f = mantra('imm',oral/'model.json',oral/'events.json','--support-distribution',
                   'original.json','--imm-request',label+'-request.json',name=label)
        assert not f['failed_subjects'] and len(f['subjects'])==30
    save(folder/'train.json',dict(events,records=[r for r in events['records'] if r['subject'] in train]))
    fit = mantra('fit',oral/'model.json','train.json','--threads','1','--max-iterations','200',name='fit')
    assert fit['converged'] and fit['population_evaluation']['failed_subjects']==0
    package = load(oral/'model.json')
    params = {p['id']:p['value'] for p in fit['model']['parameters']}
    params['omega'] = sqrt(fit['model']['random_effects'][0]['covariance'][0][0])
    for p in package['scientific_model']['parameters']:
        p['value']=params[p['id']]
    save(folder/'shared.json',package)
    adapted = npag('shared.json','train.json','adapted')
    summary = dict(original=original, parameters=params, adapted=adapted)
    save(folder/'points.json',summary)
    return summary


def curve(t, cl, v, ka):
    k=cl/v
    if ka==k:
        return 100/v*ka*t*exp(-k*t)
    return 100/v*ka*(exp(-k*t)-exp(-ka*t))/(ka-k)


def distribution(points, params):
    return [(params['CL']*exp(a),w,{t:curve(t,params['CL']*exp(a),params['V'],params['KA'])
                                   for t in times}) for a,w in points]


def normal_grid(params,n=1600):
    dz=16/n
    z=[-8+(i+.5)*dz for i in range(n)]
    return [[u*params['omega'],dz*exp(-.5*u*u)/sqrt(2*pi)] for u in z]


def update(dist,y,sd):
    logw=[log(w)-.5*fsum(((val-mu[t])/sd)**2 for t,val in y.items())
          -len(y)*log(sd*sqrt(2*pi)) for cl,w,mu in dist]
    top=max(logw)
    total=top+log(fsum(exp(a-top) for a in logw))
    return [(cl,exp(a-total),mu) for (cl,w,mu),a in zip(dist,logw)],total


def predict(dist,t,sd):
    m=fsum(w*mu[t] for _,w,mu in dist)
    var=fsum(w*(mu[t]-m)**2 for _,w,mu in dist)
    return m,sqrt(var+sd**2)


def evaluate(points,params,history):
    dist=distribution(points,params)
    result=[]
    for i in test:
        y=profiles[i]
        posterior,score=update(dist,{t:y[t] for t in history},params['SD'])
        m,s=predict(posterior,8,params['SD'])
        _,joint=update(dist,{t:y[t] for t in (*history,8)},params['SD'])
        result.append((i,y[8],m,s,joint-score))
    return result


def losses(rows):
    return (sqrt(fsum((y-m)**2 for _,y,m,s,l in rows)/len(rows)),
            fsum(l for *_,l in rows)/len(rows))


if __name__=='__main__':
    result=run(Path(sys.argv[1]).resolve()) if len(sys.argv)>1 else load(here/'points.json')
    params=result['parameters']
    print('Training fit',params)
    for name,points in [('Gaussian',normal_grid(params)),('Discrete',result['adapted'])]:
        for history in [(),(.5,),(.5,1,2,4),(4,),(.5,1,2,4,12)]:
            rows=evaluate(points,params,history)
            print(name,history,'RMSE and mean log score',*losses(rows))
            if history==(.5,1,2,4):
                for row in rows:
                    print(*row)
