"""Compare observation transforms and latent-effect transforms in disposable workspaces."""
import argparse
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
RESULTS=HERE/'results.json'
STUDIES={'asymmetry':'shash_skew_only','skew':'shash_skew_and_kurtosis','tail':'shash_kurtosis_only'}
SHAPES={'asymmetry':'declared_box_cox','skew':'declared_shash','tail':'declared_heavy_tail_t_dist'}


def read(path):
    return json.loads(path.read_text())


def check_source(source):
    root=source/'validation/random_effect_transforms/fixtures'
    for k,slug in STUDIES.items():
        assert read(HERE/(k+'.events.json'))==read(root/(slug+'.events.json'))
        info=read(root/(slug+'.truth.json'))
        assert info['truth']['cl']==4 and info['omega'][0][0]==.09
        eps,delta={'asymmetry':(.5,1),'skew':(.4,.7),'tail':(0,.2)}[k]
        assert info['generator']==dict(kind='shash',epsilon=eps,delta=delta)
    ref=source/'examples/models/transform-both-sides-box-cox'
    assert read(HERE/'tbs.events.json')==read(ref/'events.json')


def run(folder,source):
    def call(*args):
        subprocess.run([os.environ.get('MANTRA_BIN','mantra'),*args],cwd=folder,check=True,
                       stdout=subprocess.DEVNULL)
    results={}
    for name in ('asymmetry-plain','asymmetry','skew-plain','skew','tail-plain','tail','free','additive'):
        tbs=name in ('free','additive')
        study='tbs' if tbs else name.split('-')[0]
        src=HERE/((study if tbs else name)+'.mantra')
        events=HERE/(study+'.events.json')
        n=24 if tbs else 150
        assert sum(r['kind']=='observation' for r in read(events)['records'])==8*n
        out=folder/name
        package_path=src.with_suffix('.json')
        if src.exists():
            call('dsl','build',src,'--build','additive' if name=='additive' else 'base','--out-dir',name)
        else:
            out.mkdir()
        if package_path.exists():
            if src.exists():
                assert read(package_path)==read(out/'model.json'),name
            (out/'model.json').write_bytes(package_path.read_bytes())
        if name=='additive':
            assert read(HERE/'held-lambda.json')==read(out/'held.json')
            (out/'held.json').write_bytes((HERE/'held-lambda.json').read_bytes())
        package=read(out/'model.json')
        if source:
            if tbs:
                ref=source/'examples/models/transform-both-sides-box-cox'
                expected=read(ref/'model.json')
                starts=dict(CL=3,V=25,LAMBDA=1,SIGMA_TBS=.5)
                for p in expected['scientific_model']['parameters']:
                    if p['id'] in starts:
                        p['value']=starts[p['id']]
                if name=='additive':
                    assert read(out/'held.json')==read(ref/'held-lambda.json')
            else:
                variant=SHAPES[study] if study==name else 'identity'
                expected=read(source/'validation/random_effect_transforms/fixtures'/
                              (STUDIES[study]+'.'+variant+'.model.json'))
            assert expected==package,name
        args=['--threads','1'] if tbs else ['--threads','4','--max-iterations','150']
        if name=='additive':
            args+=['--held-request',out/'held.json']
        call('fit',out/'model.json',events,*args,'--output',out/'fit.json')
        fit=read(out/'fit.json')
        pop=fit['population_evaluation']
        assert fit['converged'] and pop['objective_name']=='LaplaceContinuous'
        assert pop['evaluated_subjects']==pop['total_subjects']==n and not pop['failed_subjects']
        pars={p['id']:p['value'] for p in fit['model']['parameters']}
        row=results[name]=dict(parameters=pars,nll=fit['objective'],subjects=n)
        package['scientific_model']=fit['model']
        (out/'fitted.json').write_text(json.dumps(package,indent=2)+'\n')
        call('diagnostics',out/'fitted.json',events,'--enable-shash','--output',out/'diagnostics.json')
        diag=read(out/'diagnostics.json')
        if tbs:
            row['pairs']=[[r['ipred'],r['observation']] for r in diag['residuals'] if r['record_state']=='observed']
            assert len(row['pairs'])==192
            continue
        index,=[i for i,x in enumerate(diag['eta_shrinkage']) if x['name']=='ETA_CL']
        stats=diag['eta_shrinkage'][index]
        assert len(diag['subjects'])==n
        raw=[s['eta'][index] for s in diag['subjects']]
        sd=statistics.stdev(raw)
        for k,field in [(3,'sample_skewness'),(4,'sample_excess_kurtosis')]:
            m=statistics.mean(((x-statistics.mean(raw))/sd)**k for x in raw)
            assert abs(m-(3 if k==4 else 0)-stats[field])<1e-8
        row.update({k:stats[k] for k in ('population_sd','sample_skewness','sample_excess_kurtosis',
                    'shash_epsilon','shash_delta','shash_p_value','shash_score_p_value',
                    'shash_decision_test','shash_optimization_status','sd_shrinkage_percent')})
        row['standardized']=sorted(x/stats['population_sd'] for x in raw)
        if study==name:
            first=diag['subjects'][0]
            pair,=[r for r in first['transformed_etas'] if r['effect']=='ETA_CL']
            assert pair['raw_z']==raw[0]
            cl,=[p['value'] for p in first['individual_parameters'] if p['name']=='CL_i']
            assert math.isclose(cl,pars['CL']*math.exp(pair['transformed_value']))
            row['first']=[raw[0],pair['transformed_value'],cl]
    return results


def compare(x,y):
    if isinstance(x,dict):
        assert x.keys()==y.keys()
        for key in x:
            compare(x[key],y[key])
    elif isinstance(x,list):
        for a,b in zip(x,y,strict=True):
            compare(a,b)
    elif isinstance(x,float):
        assert math.isclose(x,y,rel_tol=2e-5,abs_tol=1e-7),(x,y)
    else:
        assert x==y,(x,y)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--offline',action='store_true')
    args=parser.parse_args()
    source=args.source.resolve() if args.source else None
    if source:
        check_source(source)
    if not args.offline:
        if args.output:
            args.output.mkdir(parents=True)
            data=run(args.output.resolve(),source)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                data=run(Path(tmp),source)
        if args.record:
            assert source
            RESULTS.write_text(json.dumps(data,indent=2)+'\n')
        compare(read(RESULTS),data)
        print('Reproduced eight population fits and checked the individual effects.')
    else:
        assert set(read(RESULTS))=={'asymmetry','asymmetry-plain','skew-plain','skew','tail-plain','tail','free','additive'}
