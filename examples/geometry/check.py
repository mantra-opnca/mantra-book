"""Reproduce Chapter 12 or check the deposited numerical evidence without MANTRA."""
import argparse
import json
from math import sqrt, exp, log, pi, erf, isclose
from pathlib import Path
from subprocess import DEVNULL, run
from tempfile import TemporaryDirectory

here=Path(__file__).resolve().parent
oral=here.parent/'oral'
snapshot=here/'comparison.json'
methods=['observed-affine','observed-connection_aware','expected-affine','expected-connection_aware']


def read(path):
    return json.loads(path.read_text())


def chi5(t):
    # Regularized incomplete gamma for 5/2 by two applications of the recurrence.
    return erf(sqrt(t/2))-sqrt(2*t/pi)*exp(-t/2)*(1+t/3)


def near(x,y,tol=1e-6):
    assert isclose(x,y,abs_tol=tol),(x,y)


def check_curve(report):
    ordered=sorted(x['d_ofv'] for x in report['draws'])
    assert ordered[0]>=0
    n=len(ordered)
    assert report['counts']==dict(requested=n,evaluated=n,successful=n,failed=0)
    d=max(chi5(t)-j/n for j,t in enumerate(ordered))
    q=report['qualification']
    assert q['d_ofv']['degrees_of_freedom']==len(report['coordinate_matrix_summary']['covariance'])==5
    near(q['d_ofv']['maximum_chi_square_cdf_excess_over_empirical'],d)
    near(q['d_ofv']['one_sided_dkw_allowance'],sqrt(log(100)/(2*n)))
    assert q['qualified']==(d<=sqrt(log(100)/(2*n)))
    tails=report['parameter_summaries'][-1]['natural']['quantiles']
    return [round(v,7) for v in (d,tails[0]['value'],tails[-1]['value'])]


def first_five():
    data=read(oral/'events.json')
    data['records']=[r for r in data['records'] if r['subject'] in {'P01','P02','P03','P04','P05'}]
    assert len(data['records'])==35
    return data


def reproduce(folder):
    def command(name,events,*flags):
        run(['mantra',name,oral/'model.json',events,'--threads','1',*flags],cwd=folder,check=True,stdout=DEVNULL)

    def calculate(name,events,fit,request=None):
        flags=['--fit-result',fit]
        if request:
            flags+=['--request',request]
        command(name,events,*flags,'--output','result.json')
        return read(folder/'result.json')

    (folder/'five.json').write_text(json.dumps(first_five()))
    result={}
    for group,events,n in [('full',oral/'events.json',30),('five','five.json',5)]:
        fit=group+'-fit.json'
        command('fit',events,'--output',fit)
        fitted=read(folder/fit)
        assert fitted['converged'] and fitted['population_evaluation']['total_subjects']==n
        assert fitted['uncertainty']['counts']['requested']==0
        group_data=result[group]={}
        for i,method in enumerate(methods):
            path=here/(method+'.json')
            r=calculate('uncertainty',events,fit,path)
            assert r['provenance']['effective_relative_ridge']==0
            draws=r['draws']
            assert len(draws)==200
            if i==0:
                normals=[x['standard_normal'] for x in draws]
                group_data['point']=r['fitted_point']['natural_values']
                group_data['covariance']=r['coordinate_matrix_summary']['covariance']
                group_data['metric']=r['metric']['values']
                group_data['objective']=fitted['objective']
                group_data['normal']=normals[0]
            assert normals==[x['standard_normal'] for x in draws]
            if i%2==0:
                covariance=r['natural_matrix_summary']['covariance']
            else:
                assert covariance==r['natural_matrix_summary']['covariance']
            row=group_data[method]=dict(check=check_curve(r),first=draws[0]['coordinates'],
                first_dofv=draws[0]['d_ofv'],se=[sqrt(t[j]) for j,t in enumerate(covariance)],
                empirical_sd=sqrt(r['draw_natural_matrix_summary']['covariance'][-1][-1]))
            if group=='five':
                request=read(path)
                request['draws']['count']=5000
                (folder/'large.json').write_text(json.dumps(request))
                large=calculate('uncertainty',events,fit,'large.json')
                assert large['draws'][:200]==draws and len(large['draws'])==5000
                row['large']=check_curve(large)
                values=sorted(d['d_ofv'] for d in large['draws'])
                row['ordered_dofv']=[round(v,7) for v in values]

    # Changing B, CL and V together preserves oral area but changes IV area.
    run(['mantra','fit',here/'fraction.json',oral/'events.json','--optimizer','lbfgs',
         '--max-iterations','200','--threads','1','--output','fraction-fit.json'],
        cwd=folder,check=True,stdout=DEVNULL)
    free=read(folder/'fraction-fit.json')
    report=free['uncertainty']
    spectrum=report['metric_spectrum']
    assert free['converged'] and not report['qualification']['qualified']
    assert spectrum['numerical_rank']==5 and spectrum['outcome']=='regularized_rank_deficient'
    near(spectrum['effective_relative_ridge'],1e-6,1e-12)
    cl,_,_,b,*_=report['fitted_point']['natural_values']
    cov=report['coordinate_matrix_summary']['covariance']
    near(100*b/cl,19.78562,1e-4)
    near(sqrt(cov[0][0]+(1-b)**2*cov[3][3]-2*(1-b)*cov[0][3]),0.03762,1e-5)
    near(sqrt(cov[0][0]),2.04,0.01)

    command('explore','five.json',here/'profile.json','--fit-report','five-fit.json','--bundle','surface')
    report=read(folder/'surface/report.json')
    assert report['denominators']['successful']==report['denominators']['requested']==73
    assert report['denominators']['profile_not_converged']==0
    summary=report['summaries'][0]
    assert summary['points_in_set']==53 and summary['degrees_of_freedom']==1
    rows=[json.loads(line) for line in (folder/'surface/points.ndjson').read_text().splitlines()[1:]]
    result['profile']={'crossings':[summary[k+'_crossing'] for k in ('lower','upper')],
                       'threshold':summary['threshold'],
                       'values':[[r['axis_values'][0],r['value']-summary['reference_minimum']] for r in rows]}
    louis=calculate('uncertainty',oral/'events.json','full-fit.json',here/'louis.json')
    assert not louis['qualification']['qualified'] and louis['qualification']['metric']=='positive_definite'
    assert any(d['code']=='metric_monte_carlo' for d in louis['diagnostics'])
    result['louis_se']=louis['parameter_summaries'][0]['natural']['standard_deviation']
    for kind in ('default','narrow','screened'):
        r=calculate('sir',oral/'events.json','full-fit.json',None if kind=='default' else here/(kind+'.json'))
        i=r['iterations'][-1]
        count=r['candidate_counts']
        assert count['successful']==count['requested']==(4000 if kind=='screened' else 2000)
        assert r['uncertainty']['qualification']['qualified']==(kind!='narrow')
        assert i['proposal_under_dispersed']==(kind=='narrow')
        assert i['resample_d_ofv']['qualification']['cdf_adequate']
        weights=[x['normalized_weight'] for x in i['candidates']]
        near(i['effective_sample_size'],1/sum(w*w for w in weights))
        result[kind]=[i['effective_sample_size'],max(weights),i['distinct_resampled_candidates'],
                      i['resample_d_ofv']['dkw_effective_sample_size']]
        if kind=='screened':
            screening=r['first_proposal_screening']
            assert [x['accepted'] for x in screening]==[False,False,True]
            result['inflation']=[x['variance_inflation'] for x in screening]
    return result


def verify(data):
    for group in ('full','five'):
        r=data[group]
        x=[log(v) for v in r['point']]
        x[4]/=2
        c,g=r['covariance'],r['metric']
        for i in range(5):
            for j in range(5):
                near(sum(g[i][k]*c[k][j] for k in range(5)),int(i==j))
            near((2 if i==4 else 1)*r['point'][i]*sqrt(c[i][i]),r[methods[0]]['se'][i])
        v=[a-b for a,b in zip(r[methods[0]]['first'],x)]
        near(sum(v[i]*g[i][j]*v[j] for i in range(5) for j in range(5)),sum(z*z for z in r['normal']))
        for method in methods:
            assert r[method]['check'][0]<sqrt(log(100)/400)
    f=data['full']
    near(data['louis_se'],.190127,.00001)
    c=f['covariance']
    near(c[1][2]/sqrt(c[1][1]*c[2][2]),.865590)
    near(sqrt(c[1][1]+c[2][2]-2*c[1][2]),.007190)
    for i,method in enumerate(methods):
        small=data['five'][method]
        excess=small['large'][0]
        ordered=small['ordered_dofv']
        assert len(ordered)==5000 and ordered==sorted(ordered) and ordered[0]>=0
        near(max(chi5(x)-j/len(ordered) for j,x in enumerate(ordered)),excess,1e-7)
        near(ordered[4749],[13.20,9.24,13.03,14.08][i],.005)
        assert sum(x<=6 for x in ordered)==[3476,3888,3488,3254][i]
        near(chi5(11.07049769),.95)
        near(chi5(6),.6938,.00005)
        assert (excess<sqrt(log(100)/10000))==(i==1)
    profile=data['profile']
    rows=profile['values']
    assert len(rows)==73
    h=profile['threshold']
    roots=[x+(h-y)*(u-x)/(z-y) for (x,y),(u,z) in zip(rows,rows[1:]) if (y-h)*(z-h)<0]
    assert len(roots)==2
    for est,reported,value in zip(roots,profile['crossings'],[.004920,.070438]):
        near(est,reported)
        near(exp(2*est),value)
    for name,ess in [('default',295.264),('narrow',5.690),('screened',369.351)]:
        n,weight,unique,effective=data[name]
        near(n,ess,.001)
        near(effective,1/(1/400+1/n))


def compare(x,y):
    if isinstance(x,dict):
        assert x.keys()==y.keys()
        for k in x:
            compare(x[k],y[k])
    elif isinstance(x,list):
        assert len(x)==len(y)
        for a,b in zip(x,y):
            compare(a,b)
    else:
        near(x,y,.00001)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    options=parser.add_mutually_exclusive_group()
    options.add_argument('--arithmetic',action='store_true')
    options.add_argument('--record',action='store_true')
    options.add_argument('--write-five',type=Path)
    args=parser.parse_args()
    if args.write_five:
        with args.write_five.open('x') as f:
            json.dump(first_five(),f,indent=2)
        raise SystemExit(0)
    if not args.arithmetic:
        with TemporaryDirectory() as folder:
            new=reproduce(Path(folder))
        verify(new)
        if args.record:
            snapshot.write_text(json.dumps(new,indent=2)+'\n')
        else:
            compare(new,read(snapshot))
    verify(read(snapshot))
    print('Checked Chapter 12 geometry, nuisance profile, draw diagnostics and SIR.')
