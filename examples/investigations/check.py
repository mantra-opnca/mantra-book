"""Reproduce the optimizer, boundary, path and design comparisons with MANTRA."""
from math import exp, log, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
from planning import planning

here = Path(__file__).resolve().parent
oral = here.parent/'oral'
model = oral/'model.json'
events = oral/'events.json'
schedule = [.5,1,2,4,8,12]
starts = [4,30,1]
weights = [.2,.6,.2]
rates = [.5,1,2]
references = [25.37803041,26.72875820,27.49761853]
designs = {
    'local': ([.85792273,3.53224571,11.78925343],26.72875820),
    'average': ([.79346847,3.52942739,12.14525221],26.31473761),
    'pooled': ([.95138573,2.84715938,11.11376187],26.65557312),
    'minimum': ([.73513434,3.66727607,12.85088898],.78778205),
    'tail': ([1.04618799,4.78520501,14.31179580],25.30444423),
}
paths = [
    ([4.06649227,29.17989249,.94604340],2.97805,73.96797),
    ([3.934586,30.84316,1.05703],3.02269,-49.59082),
    ([4.06552682,29.15819223,.94575822],2.99989,65.80309),
    ([3.93365070,30.82188156,1.05678591],2.99989,-57.90996),
]
slice_points = [(1e-12,-36.14435),(1e-6,-36.15328),(.0001,-37.02551),(.001,-43.95829),
                (.01,-71.01623),(.04,-78.91413),(.09,-75.03303)]


def close(x,y,tol=1e-5):
    assert abs(x-y)<tol, (x,y)


def run(*args):
    return json.loads(subprocess.check_output(['mantra',*args]))


def curve(t,p):
    cl,vol,ka = p
    k = cl/vol
    return 100*ka/vol*(exp(-k*t)-exp(-ka*t))/(ka-k)


def metric(times,ka):
    def derivative(t,j,h=1e-5):
        p = [4,30,ka]
        p[j] *= exp(h)
        q = [4,30,ka]
        q[j] *= exp(-h)
        return (curve(t,p)-curve(t,q))/(2*h)
    columns = [[derivative(t,j) for t in times] for j in range(3)]
    return [[sum(x*y for x,y in zip(a,b))*30/.08**2 for a in columns] for b in columns]


def determinant(m):
    (a,b,c),(d,e,f),(g,h,i) = m
    return a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)


def compare_designs():
    for name,(times,value) in designs.items():
        matrices = [metric(times,k) for k in rates]
        phi = [log(determinant(m)) for m in matrices]
        eff = [exp((p-r)/3) for p,r in zip(phi,references)]
        pool = [[sum(w*m[i][j] for w,m in zip(weights,matrices)) for j in range(3)]
                for i in range(3)]
        mean = sum(w*p for w,p in zip(weights,phi))
        left,tail = .25,0
        for p,w in sorted(zip(phi,weights)):
            share = min(left,w)
            tail += p*share/.25
            left -= share
        close(dict(local=phi[1],average=mean,pooled=log(determinant(pool)),
                   minimum=min(eff),tail=tail)[name],value)
        print(name,'log determinants',*[round(x,5) for x in phi],
              'efficiencies',*[round(x,5) for x in eff], 'mean',round(mean,5))


def arithmetic():
    g = metric(schedule,1)
    for i,j,v in [(1,1,49977),(2,1,-21032),(2,2,12598)]:
        close(g[i][j],v,.5)
    close(100/(49977-21032**2/12598),.00673)
    u = [-.256953884,.431999582,.864494686]
    for row,x in zip(g,u):
        close(sum(a*b for a,b in zip(row,u)),2186.25258*x,.0001)
    for point,r,_ in paths:
        close(sqrt(30*sum(((curve(t,point)-curve(t,starts))/.08)**2 for t in schedule)),r,.001)
    close((slice_points[1][1]-slice_points[0][1])/(1e-6-1e-12),-8900,60)
    compare_designs()


def fit(method):
    f = run('fit',model,events,'--optimizer',method,'--threads','1','--max-iterations','100')
    pop = f['population_evaluation']
    assert pop['objective_name']=='LaplaceContinuous'
    assert pop['evaluated_subjects']==pop['total_subjects']==30
    return f


def boundary(folder):
    scoring = fit('fisher')
    assert scoring['converged'] and scoring['boundary_diagnostics']
    assert any('21 of 23' in x for x in scoring['boundary_diagnostics'])
    u = scoring['uncertainty']
    assert not u['qualification']['qualified']
    assert u['metric_spectrum']['numerical_rank']==4
    assert u['metric_spectrum']['outcome']=='regularized_rank_deficient'
    close(scoring['model']['parameters'][-1]['value'],.197950)
    close(scoring['iterations'][-1]['gradient_norm'],5.53e-7,2e-8)
    package = json.loads(model.read_text())
    package['scientific_model'] = scoring['model']
    block = package['scientific_model']['random_effects'][0]
    close(log(block['covariance'][0][0]),log(3.79e-67),.01)
    block.pop('covariance_cholesky',None)
    for q,target in slice_points:
        block['covariance'] = [[q]]
        path = folder/'slice.json'
        path.write_text(json.dumps(package))
        report = run('evaluate-population',path,events)
        assert report['evaluated_subjects']==report['total_subjects']==30
        close(report['objective'],target)
        print(q, report['objective'])
    return scoring


def optimization(scoring):
    for f,index,first,last,trials,converged in [
        (scoring,1,1512.84901,-36.14435,24,True),
        (fit('natural-gradient'),1,-87.24066,-196.98697,101,False),
        (fit('rtr'),0,2528.16866,-197.32944,17,True)]:
        close(f['iterations'][index]['objective'],first)
        close(f['objective'],last)
        assert sum(x['evaluations']['trial'] for x in f['iterations'])==trials
        assert f['converged']==converged


def geometry(folder):
    request = here/'path.json'
    d = run('geometry',model,events,'--request',request)
    assert d['information']['kind']=='individual_expected_fim_at_eta_zero'
    for row,ref in zip(d['information']['values'],metric(schedule,1),strict=True):
        for x,y in zip(row,ref,strict=True):
            close(x,y,.001)
    c = d['curvature']
    assert c['scalar_stable'] and c['sectional'][0]['stable']
    close(c['scalar_curvature'],-5.01284e-5,1e-9)
    close(c['sectional'][0]['value'],-3.6291e-6,1e-10)
    assert d['metric_field_provenance']['metric_evaluations']==dict(requested=2191,evaluated=2191,failed=0)
    g = d['geodesic_probes']
    assert g['attempted_branches']==g['completed_branches']==2
    straight, = [a for a in d['weak_direction_probes']
                 if a['direction_index']==2 and a['scaling']=='unit_information_distance']
    by_sign = sorted(straight['branches'],key=lambda x:x['parameter_values'][2]['value'])
    endpoints = []
    for branch in g['probes'][0]['branches']:
        assert branch['max_norm_drift']<5e-8 and branch['refinement']['relative_endpoint_delta']<3e-11
        assert branch['termination']['reason']=='completed'
        endpoints.append(branch['endpoint_evaluation'])
    by_sign += sorted(endpoints,key=lambda x:x['parameter_values'][2]['value'])
    for b,(point,r,change) in zip(by_sign,paths,strict=True):
        close(b['objective_change'],change,.0001)
        for v,p in zip(b['parameter_values'],point,strict=True):
            close(v['value'],p)
        assert len(b['predictions'])==180
        close(sqrt(sum((q['prediction_change']/.08)**2 for q in b['predictions'])),r)
    data = json.loads(events.read_text())
    data['records'] = [r for r in data['records'] if r['kind']=='dose' or r['time']==8]
    path = folder/'single.json'
    path.write_text(json.dumps(data))
    failed = run('geometry',model,path,'--request',request)
    assert failed['curvature']['diagnostics'][0]['code']=='metric_not_positive_definite_at_anchor'
    assert failed['geodesic_probes']['failed_branches']==2


def design_runs(folder):
    for name,data,request in planning():
        a,b = folder/'three.json',folder/'request.json'
        a.write_text(json.dumps(data))
        b.write_text(json.dumps(request))
        d = run('design-sampling',model,a,b,'--threads','4')
        s = d['selected']
        assert d['search']['not_evaluable_evaluations']==0 and s['status']=='evaluable'
        times,value = designs[name]
        close(s['value'],value)
        for k,t in enumerate(times,1):
            close(s['design']['groups'][0]['times']['t'+str(k)],t,.0001)
        if name=='minimum':
            for row,target in zip(d['worlds']['reference_optima'],references,strict=True):
                close(row['value'],target)
            close(s['search_value'],.78714503)


if __name__=='__main__':
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        if '--slice' in sys.argv:
            boundary(folder)
        else:
            arithmetic()
            if '--arithmetic' not in sys.argv:
                optimization(boundary(folder))
                geometry(folder)
                design_runs(folder)
            print('Optimizer, variance, information path and design checks passed.')
