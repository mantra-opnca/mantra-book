"""Check the optimizer inventory, trial merits, searches and stage boundaries."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = [HERE.parent/'oral'/name for name in ('model.json','events.json')]
JOINT = 'joint-simultaneous'
REGISTRY = json.loads((HERE/'registry.json').read_text())
RESULTS = json.loads((HERE/'results.json').read_text())


def close(x,y):
    assert abs(x-y)<1e-5, (x,y)


def check_text(source):
    catalog = json.loads((ROOT/'reference/catalog.json').read_text())
    arg, = [a for a in catalog['commands']['fit']['arguments'] if a['id']=='optimizer']
    assert set(arg['possible_values']) == set(REGISTRY) | {'riemannian-trust-region'}
    text = (ROOT/'chapters/optimization.qmd').read_text()
    for name in REGISTRY:
        assert f'`{name}`' in text, name
    if source:
        matrix = json.loads((source/'validation/optimizer_capabilities/reports/matrix.json').read_text())['cells']
        for feature in ('occasion effects','group effects','FREM, continuous'):
            assert matrix[feature][JOINT].startswith('refused:') and matrix[feature]['rtr']=='runs'
        study = (source/'validation/joint_simultaneous_step/README.md').read_text()
        assert '| trust-region | enabled | 20/20 | 20/20 | 17/20 |' in study
        assert '| 2 (`tier2_1cmt_oral_sparse`) | `rtr` | 20/20 |' in study
        guide = (source/'docs/global-start.md').read_text()
        assert '25 of 41' in guide and '`gage` reached 13 and `cma-es` 14' in guide


def run(*args):
    return json.loads(subprocess.check_output(['mantra',*args],text=True))


def fit(method,limit=100,*opts):
    if method=='non-centered':
        method,opts=JOINT,('--latent-coordinates','non-centered')
    d=run('fit',*STUDY,'--optimizer',method,'--max-iterations',str(limit),'--threads','1',*opts)
    p=d['population_evaluation']
    assert p['objective_name']=='LaplaceContinuous'
    assert p['evaluated_subjects']==p['total_subjects']==30 and p['failed_subjects']==0
    return d


def locals_and_trace(work):
    for name,(count,converged,value,qualified) in RESULTS['methods'].items():
        d=fit(name)
        assert len(d['iterations'])==count and d['converged']==converged, name
        close(d['objective'],value)
        if name=='euclidean':
            assert sum(i['evaluations']['trial'] for i in d['iterations'])==682
        if name=='rbfgs':
            assert d['model']['parameters'][0]['value']>1e9 and d['uncertainty_unavailable']
        print(name,count,d['objective'],converged,qualified)
        assert (d['uncertainty'] or {}).get('qualification',{}).get('qualified')==qualified
        if name==JOINT:
            joint=d
        elif name=='rbfgs':
            assert any('derivatives' in note for note in d['boundary_diagnostics'])
    for limit,(merit,marginal) in enumerate(RESULTS['merit_and_marginal'],1):
        d=fit(JOINT,limit)
        trace=d['iterations']
        assert len(trace)==limit and trace==joint['iterations'][:limit]
        assert d['converged']==(limit==15)
        assert d['objective_decomposition']['trace_kind']=='joint_merit'
        close(trace[-1]['objective'],merit)
        close(d['objective'],marginal)
        print(f'{limit:2}  {merit:14.8f}  {marginal:14.8f}  {merit-marginal:+12.8f}')
    assert trace[6]['rejection_reason']=='poor-model-agreement'
    saved=work/'joint.json'
    saved.write_text(json.dumps(joint))
    spec=run('plot','trace',saved)
    assert spec['tables'][0]['columns'][1]['values']['data']==[r['objective'] for r in trace]


def pipelines(work):
    recovery=run('fit-pipeline',*STUDY,HERE/'recovery.json','--threads','1')
    assert [recovery[k] for k in ('planned','ran','failed','not_run')]==[3,2,0,1]
    assert recovery['authoritative_stage']=='direct'
    assert recovery['stages'][1]['outcome']['kind']=='not_run'
    direct=recovery['stages'][2]['outcome']['result']['payload']['result']
    close(direct['objective_decomposition']['initial']['population']['total_nll'],2862.576454)
    close(direct['objective'],-197.329445)
    for mode,ran,authority,terminal in [
            ('strict',1,None,103.737164),('finite',2,'marginal',-197.329445),
            ('short',2,None,69.544419),('full',2,'marginal',-197.329445),
            ('alone',1,'joint',-197.329445)]:
        request=json.loads((HERE/'pipeline.json').read_text())
        stages=request['stages']
        if mode=='strict':
            del stages[0]['continuation']
        if mode=='short':
            stages[1]['config']['max_iterations']=1
        if mode in ('full','alone'):
            stages[0]['config']['max_iterations']=100
        if mode=='alone':
            stages.pop()
        path=work/(mode+'.json')
        path.write_text(json.dumps(request))
        bundle=work/'joint-run'
        opts=['--bundle',bundle] if mode=='finite' else []
        report=run('fit-pipeline',*STUDY,path,'--threads','1',*opts)
        if mode=='finite':
            assert run('verify-bundle',bundle)['valid']
            report=json.loads((bundle/'pipeline-result.json').read_text())
            for stage,kind,n,value in [('joint','joint_merit',0,103.737164),
                                       ('marginal','optimizer_iterations',12,-197.329445)]:
                obj=run('objective-decomposition',bundle/('stage-'+stage+'.json'),'--format','json')
                assert obj['path']['trace_kind']==kind and obj['path']['accepted_points']==n
                close(obj['population']['total_nll'],value)
            a,b=[s['outcome']['result']['payload']['result'] for s in report['stages']]
            assert not a.get('uncertainty') and b['uncertainty']['qualification']['qualified']
            close(b['iterations'][0]['objective'],69.544419)
        assert report['planned']==len(stages) and report['failed']==0
        assert report['ran']==ran and report['not_run']==len(stages)-ran
        assert report.get('authoritative_stage')==authority
        records=report['stages']
        first=records[0]['outcome']['result']
        h=first['header']
        assert h['finite_accepted_point'] and h['converged']==(mode in ('full','alone'))
        assert h['standing']['failed_subjects']==0
        if not h['converged']:
            close(first['payload']['result']['iterations'][-1]['objective'],109.955579)
            close(h['standing']['objective'],103.737164)
        if ran==2:
            t=records[1]['transfer_in']
            assert t['source_stage']=='joint' and t['latent_seed']=='none'
            if not h['converged']:
                assert t['continued_from_unconverged']
                close(t['transfer']['parameters']['CL'],4.152772)
            final=records[1]['outcome']['result']['payload']['result']
            close(final['objective_decomposition']['initial']['population']['total_nll'],h['standing']['objective'])
            assert len(final['iterations'])==(13 if mode=='finite' else 1)
            # A separate marginal fit from the exported package starts cold.
            model=work/'seed.json'
            package=json.loads(STUDY[0].read_text())
            package['scientific_model']=h['model']
            model.write_text(json.dumps(package))
            standalone=run('fit',model,STUDY[1],'--optimizer','rtr','--threads','1',
                           '--max-iterations',str(stages[1]['config']['max_iterations']))
            assert standalone['iterations']==final['iterations']
            close(standalone['objective'],final['objective'])
        close(records[ran-1]['outcome']['result']['header']['standing']['objective'],terminal)
        print(mode,report['ran'],report['failed'],report['not_run'],authority,terminal)


def searches():
    for name,n,value in [('multistart',6,-197.329445),('ess',36,-197.329445),
                         ('gage',8,193.110494),('cma-es',8,254.500889)]:
        d=fit(name,100,'--search-request',HERE/(name+'.json'))
        g=d['global_search']
        assert g['stop']=='budget_exhausted' and d['converged']==('polish' in g)
        assert g['totals']['requested']==g['totals']['evaluated']==g['totals']['finite']==n
        close(d['objective'],value)
        if name=='multistart':
            assert g['totals']['by_origin']==dict(sobol_start=5,package_start=1)
            for f,start in zip(g['polish']['fits'],[700.029535,1503.986397,2862.576454],strict=True):
                close(f['representative']['value'],start)
                r=f.get('result',d)
                assert r['converged']
                close(r['objective'],value)
        if name=='ess':
            assert g['totals']['by_origin']['local_solution']==1
        print(name,n,d['objective'],d['converged'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path)
    parser.add_argument('--offline',action='store_true')
    args=parser.parse_args()
    check_text(args.source)
    if not args.offline:
        assert {x['name']:[x[k] for k in ('family','status','objective','latent_structures','marginal_approximation')]
                for x in run('optimizers')}==REGISTRY
        with TemporaryDirectory() as directory:
            locals_and_trace(Path(directory))
            pipelines(Path(directory))
            searches()
