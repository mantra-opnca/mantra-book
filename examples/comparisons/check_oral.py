"""Check computed results, or the arithmetic behind the published tables without MANTRA."""
import json
from math import exp, isclose, log, sqrt
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import oral


def close(value, reference, tol=.00006):
    assert isclose(value, reference, abs_tol=tol), (value, reference)


# Estimates, SEs on the log chart, correlation and typical peak time with two SEs.
schedules = {
    'full': (5.05418,25.00837,1.41017,.03762,.01160,.86559,1.6081,.02264,.02450),
    'early': (4.46350,26.50186,1.53099,.13275,.06007,.99317,1.61988,.03610,.09915),
    'late': (5.34385,24.97643,.96585,.04641,.15635,.38058,2.00459,.17565,.19799),
    'spread': (5.05751,25.18118,1.43821,.03798,.01280,.82883,1.59098,.02299,.02503),
}
for cl,v,a,*_,t,se,diagonal in schedules.values():
    close(log(a*v/cl)/(a-cl/v),t)
close(100/5.054175,19.78562)
close(100/5.054175*exp(.041636/2),20.20184)
close(100/5.054175*exp(.132611),22.59134)
close(exp(-7.4432),.000585,.000001)
close(6*log(2)-3*.5**2/(8*.08**2),-10.48955)
close(180*log(2)-3*.5**2/(8*.08**2),110.12,.005)


def check(folder):
    def read(name):
        return json.loads((folder/(name+'.json')).read_text())
    def parameters(fit):
        return {p['id']:p['value'] for p in fit['model']['parameters']}
    for key, reference in schedules.items():
        fit = read(key+'-fit')
        pars = parameters(fit)
        cl,v,a = [pars[n] for n in ('CL','V','KA')]
        k = cl/v
        t = log(a/k)/(a-k)
        g = (k*t-1)/(a-k)
        d = [g,-g,(1-a*t)/(a-k)]
        u = fit['uncertainty']
        assert u['qualification']['qualified']
        assert u['provenance']['metric']['kind']=='observed_laplace_hessian'
        summary = u['coordinate_matrix_summary']
        assert summary['parameters'][:3]==['log_CL','log_V','log_KA']
        c = summary['covariance']
        indices = range(3)
        se = sqrt(sum(d[i]*d[j]*c[i][j] for i in indices for j in indices))
        diag = sqrt(sum(d[i]**2*c[i][i] for i in indices))
        values = cl,v,a,sqrt(c[0][0]),sqrt(c[2][2]),c[1][2]/sqrt(c[1][1]*c[2][2]),t,se,diag
        for value,want in zip(values,reference,strict=True):
            close(value,want)
    for key, count, first in [('full',17,2528.1687),('twice',26,2883.3104),('scaled',17,2528.1687)]:
        fit = read(key+'-fit')
        assert fit['converged'] and len(fit['iterations'])==count
        close(fit['objective'],-197.329445)
        close(fit['iterations'][0]['objective'],first,.001)
    for key,cl,v,sd,var,individual in [
            ('full',5.05418,25.00837,.05693,.041636,4.4265),
            ('twice',10.10835,50.01674,.05693,.041636,8.8529),
            ('dose',5.99204,23.19598,.32314,.517272,230.4559),
            ('sample',5.02483,25.09048,.06333,.043291,3.8870)]:
        fit = read(key+'-fit')
        assert fit['uncertainty']['qualification']['qualified']
        pars = parameters(fit)
        for k,val in [('CL',cl),('V',v),('SD',sd)]:
            close(pars[k],val)
        close(fit['model']['random_effects'][0]['covariance'][0][0],var)
        p, = [p for p in fit['population_evaluation']['subjects'] if p['subject']=='P01']
        close(pars['CL']*exp(p['eta'][0]),individual,.001)
        if key=='full':
            close(p['hessian_log_determinant'],7.4432)
    short = read('short-fit')
    assert not short['converged'] and short['uncertainty']['qualification']['metric']=='regularized_indefinite'
    close(short['iterations'][-1]['gradient_norm'],248.86,.005)
    close(short['uncertainty']['parameter_summaries'][0]['coordinate']['standard_deviation'],.0433)
    for k, values in [('full',[2.9369,2.2364,1.1096,.5467]),('sample',[3.0195,2.3925,1.2957,.6973])]:
        residuals = [r for r in read(k+'-fit')['diagnostics']['residuals'] if r['subject']=='P01' and r['time']>=2]
        for r,want in zip(residuals,values,strict=True):
            close(r['ipred'],want)
        if k=='sample':
            close(residuals[2]['iwres'],4.36,.005)
            close(residuals[3]['iwres'],-2.61,.005)
    for key,expected in [('full-laplace',-197.329444795),('seven-laplace',-197.329444694),
                         ('full-agq',-197.333441646),('seven-agq',-197.333441748)]:
        ev = read(key)
        assert ev['failed_subjects']==0 and ev['total_subjects']==30
        if key.endswith('agq'):
            assert ev['marginal_approximation']['nodes_per_dimension']==7
        close(ev['objective'],expected,2e-8)
    first, last = [read(name+'-evaluation') for name in ['FirstOrderGaussianContinuous','LaplaceContinuous']]
    for ev,val in [(first,-192.989963),(last,-197.329445)]:
        assert ev['objective_name']=='LaplaceContinuous' and all(s['converged'] for s in ev['subjects'])
        close(ev['objective'],val)
    a,b = [{s['subject']:s['laplace_nll'] for s in ev['subjects']} for ev in (first,last)]
    delta = {i:a[i]-b[i] for i in a}
    assert len(a)==len(b)==30 and sum(x>0 for x in delta.values())==17 and max(delta,key=delta.get)=='P28'
    close(delta['P28'],1.24443)
    close(min(delta.values()),-.88998)
    one, two = [read(k+'-sim')['records'] for k in ('full','twice')]
    assert len(one)==360
    for a,b in zip(one,two,strict=True):
        assert all(a[key]==b[key] for key in ('replicate','source_row','subject','eta'))
        close(b['prediction'],2*a['prediction'],1e-10)
        close(b['simulated_observation']-a['simulated_observation'],a['prediction'],1e-10)
    for a,b in zip(read('reference-predictions'),read('repeat-predictions'),strict=True):
        assert a['subject']==b['subject'] and a['time']==b['time']
        if a['subject']=='P01' and a['time']>4:
            close(b['prediction'],{8:3.50827,12:2.09888}[a['time']])
        else:
            close(a['prediction'],b['prediction'])


if __name__=='__main__' and '--arithmetic' not in sys.argv:
    with TemporaryDirectory() as tmp:
        oral.run(Path(tmp))
        check(Path(tmp))
    print('Reproduced the oral comparisons, including the stopped run.')
