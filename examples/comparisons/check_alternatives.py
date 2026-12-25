"""Check the comparisons in Chapters 14–20 with or without the executable."""
from math import sqrt
from pathlib import Path
from statistics import stdev
import sys
from tempfile import TemporaryDirectory
import alternatives as a


def close(x, y, tol=.0001):
    assert abs(x-y) < tol, (x,y)


def compare(row, expected, tol=.0001):
    assert len(row) == len(expected)
    for x,y in zip(row,expected):
        close(x,y,tol)


changes = [-.1227,-.7617,.0826,.9409,-.041,.1156]
close(sum(changes),.21373,.0002)
close(stdev(changes)*sqrt(6),1.3392,.0003)
for row,expected in zip(a.histories(),[
        (0,5.15650,1.09266,.29168,6.52508),(1,5.32999,1.04856,.26989,6.40524),
        (4,4.48413,.06197,.98444,1.03161),(5,4.48295,.06613,.98215,1.03634)]):
    compare(row,expected)


def check(folder):
    def read(key):
        return a.read(folder/(key+'.json'))
    def stage(key):
        return read(key)['payload']['result']
    for ref in ['50','70']:
        candidate = read('screen'+ref)['candidates'][0]
        close(candidate['score']['efficient_score'][0],9.628202)
        close(candidate['gate']['adjusted_p_value'],.0245604,.000001)
        assert candidate['confirm']['outcome']=='converged'
        close(candidate['confirm']['estimates']['SCR1_1'],.427468)
    params = {p['id']:p['value'] for p in read('weight-fit')['model']['parameters']}
    compare([params['CL'],params['b_WT']],[5.28193,.42747])
    paired = []
    for key,total in [('null',30.87696),('weight',31.09069)]:
        d = read(key+'-density')
        assert d['estimand']=='PlugInHeldOutDensity' and d['qualified'] and not d['failures']
        close(d['log_predictive_density'],total)
        assert min(r['effective_sample_size'] for r in d['subjects'])>3800
        paired.append({r['subject']:r['log_predictive_density'] for r in d['subjects']})
    left,right = paired
    assert left.keys()==right.keys()
    compare([right[k]-left[k] for k in sorted(left)],changes)
    for g,cl,var,lik in [('1.05',4.53601,.059498,-193.58590),('1.2',4.98943,.05,-197.04768),
                         ('2',5.04187,.049868,-197.10146)]:
        f = read('map'+g)
        p = f['population_prior']
        assert f['converged'] and p['objective']=='map(LaplaceContinuous)'
        compare([f['model']['parameters'][0]['value'],f['model']['random_effects'][0]['covariance'][0][0],
                 p['components']['likelihood']],[cl,var,lik])
    for key,obj,se in [('sample256',2862.62156,.084759),('sample1024',2862.573136,.041862),
                       ('sample4096',2862.56908,.020878),('score4',-148.608598,.04191),
                       ('score16',-148.61594,.04191),('score64',-148.618196,.04191)]:
        r = stage(key)
        assert r['objective_name']=='ImportanceSamplingContinuous' and r['qualified']
        assert r['total_subjects']==30 and r['failed_draws']==r['zero_weight_draws']==0
        compare([r['objective'],r['standard_error']],[obj,se])
    for n,train,test in [('4',162.396,154.007),('16',161.026,153.21957),('64',160.557,152.9722)]:
        r = stage('vi'+n)
        assert r['stop']=='budget' and not r['converged']
        assert not any(i['failed_trials'] for i in r['iterations'])
        compare([r['training_objective'],r['objective']],[train,test],.001)
    for penalty,x,y,lik in [('0.1',1.09821,-.71689,-165.50775),('1',.39064,0,-165.11446),
                            ('5',.23596,0,-164.64430),('15',0,0,-162.87499),('30',0,0,-162.87499)]:
        f = read('lasso'+penalty)
        assert f['converged']
        compare([p['value'] for p in f['model']['parameters'][-2:]]+
                [f['group_lasso']['components']['likelihood']],[x,y,lik])


if '--arithmetic' not in sys.argv:
    with TemporaryDirectory() as temp:
        a.run(Path(temp))
        check(Path(temp))
