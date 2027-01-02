"""Account for MANTRA guides by chapter. A route is an editorial assignment, not proof of completeness."""
import json
import hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
# Each document has a primary home. Other chapters can use it as well.
ROUTES = {
    'introduction': 'architecture',
    'study-data': 'adppk-import data-binding reset-steady-state-conventions unit-definitions',
    'model-language': 'model-text model-text-reference model-text-extensions model-text-coverage',
    'structural-models': 'model-ir model-macros model-authoring model-events model-map',
    'random-effects': 'covariate-trajectories',
    'observation-models': 'likelihood-library log-space-predictions',
    'simulation': 'derived-metrics output-traces virtual-population-events',
    'marginal-likelihood': 'agq lower-laplace objective-decomposition',
    'optimization': 'benchmark-fit conventional-trust-region global-start',
    'staged-estimation': 'first-order-recovery fit-pipeline iterative-two-stage segmented-iov',
    'convergence': 'saddle-audit',
    'identifiability': 'curvature-geodesics identifiability structural-identifiability surface-exploration',

    'diagnostics': 'nca-check vpc geometric-residuals',
    'covariates': 'covariate-screening covariate-search frem',
    'model-selection': 'model-averaging model-discrimination model-screening tuning',
    'bayesian-inference': 'population-priors posterior-sampling',
    'monte-carlo': 'extended-inference importance-em saem',
    'nonparametric': 'nonparametric',
    'variational': 'gp-flow-geometry variational',
    'high-dimensional': 'bayesian-covariate-search effect-discovery group-lasso neural-networks postre',
    'joint-models': 'model-composition composite-scores',
    'aggregate-data': 'aggregate-integration',
    'systems-pharmacology': 'model-reduction nlme-model-reduction pbpk qsp qsp-sbi qsp-vpop',
    'experimental-design': 'experimental-design observation-limits',
    'dose-selection': 'decision-analysis',
    'causal-inference': 'causal-er',
    'bioequivalence': 'mie-bioequivalence',
    'projects': 'project-contract project-guide',
    'execution': 'execution-contract job-contract remote-execution',
    'plotting': 'plotting',
    'figures': 'mmf',
    'commands': 'cli-output',
    'artifacts': 'document-authoring',
    'notation': 'references/README',
    'technical-reading': 'differential-equation-classes differential-dae differential-dde differential-pde differential-sde',
    'interchange': 'exchange',
    'interfaces': 'tui',
    'ai-assisted': 'agents agent-context/capabilities agent-context/grammar-boundary agent-context/scientific-constraints',
}
# Engineering notes and design proposals have no independent user contract.
INTERNAL = {
    'implementation and contribution conventions': 'ci agent-context/repo-map code-harmonization-g3 extending-optimizers extending-parameter-blocks',
    'roadmap, not a capability list': 'fim_riemannian_nlme_engine_scientific_development_spec',
}
# Hardware studies inform the execution chapter. Device-specific timings are not defaults.
ROUTES['execution'] += ' ' + ' '.join('accelerator-followup/'+key for key in
    'README backward-pass lanes-and-launches laplace-fits-design laplace-fits long-records stiff'.split())


def verify(source=None, refresh=False):
    keys={item['key'] for item in json.loads((ROOT/'contents.json').read_text())}
    assert set(ROUTES)<=keys
    names=[n+'.md' for group in (ROUTES,INTERNAL) for text in group.values() for n in text.split()]
    assert len(names)==len(set(names))
    record=ROOT/'reference/guides.json'
    inputs=json.loads(record.read_text())
    if not refresh:
        assert set(names)=={n for n in inputs if n.endswith('.md')}
    if source:
        docs=source/'docs'
        diff=set(names)^{p.relative_to(docs).as_posix() for p in docs.rglob('*.md')}
        if diff:
            raise ValueError(f'Review the guide assignments: {sorted(diff)}')
        paths=sorted(names+[p.relative_to(docs).as_posix() for p in (docs/'requests').glob('*.json')])
        observed={n:hashlib.sha256((docs/n).read_bytes()).hexdigest() for n in paths}
        changed=sorted(k for k in inputs.keys() | observed.keys() if inputs.get(k)!=observed.get(k))
        if changed and not refresh:
            raise ValueError(f'Review changed guidance: {changed}')
        if refresh:
            record.write_text(json.dumps(observed,indent=2)+'\n')
        check_studies(source/'validation')


def check_studies(base):
    def read(name):
        return json.loads((base/name).read_text())
    slurm='slurm_ssh.lua'
    assert (ROOT/'examples/authoring'/slurm).read_bytes()==(base/'remote_execution/fixtures'/slurm).read_bytes()
    import subprocess, sys
    subprocess.run([sys.executable, 'examples/worked/run.py', '--source', str(base.parent)], check=True)
    subprocess.run([sys.executable, 'scripts/test_coverage.py'], check=True)
    subprocess.run([sys.executable,ROOT/'examples/joint/results.py','--source',base.parent],check=True)
    site=read('remote_execution/reports/remote_slurm.json')['runs']
    assert len(site)==4 and all(r['state']=='completed' and r['identical_to_the_direct_run_at_the_site'] for r in site)
    lua=next(r for r in site if r['profile']=='slurm (one Lua file)')
    assert lua['resources']==dict(queue='batch',cpus=1,time_limit_minutes=60)
    assert {'Partition=batch','CPUs/Task=1','TimeLimit=01:00:00'}<=set(lua['slurm_says'])
    for model in (ROOT/'examples/events').glob('*.model.json'):
        assert model.read_bytes()==(base/'tte_processes/fixtures'/model.name).read_bytes()
    processes=read('tte_processes/reports/processes.json')
    assert processes['agq_nodes']==15 and len(processes['arms'])==6
    for arm in processes['arms'].values():
        assert arm['fits']['converged']==arm['fits']['fitted']==arm['fits']['planned']==60
        assert arm['simulation']['replicates']==60 and arm['simulation']['failures']==0
    shift=processes['arms']['assessed']['fits']['wrong_shift']
    assert [round(shift[k]['mean_log_shift'],3) for k in ('G','H0')]==[2.205,-1.665]
    discrete=read('discrete_geometry/reports/study.json')
    assert discrete['subjects']==discrete['replicates']==200 and not discrete['failed']
    assert (discrete['quadrature_nodes'],discrete['more_quadrature_nodes'])==(15,40)
    cases=discrete['cells']
    assert cases['binary_one']['expected']['smallest_unit_eigenvalue']<1e-12
    assert [cases['binary_one']['fits'][k]['observed']['qualified'] for k in
            ('laplace','quadrature','quadrature_more')]==[200,88,3]
    wide=cases['binary_wide']['expected']['operators']
    assert [round(wide[k]['factor'],2) for k in ('conditional_at_zero','laplace_score')]==[10.13,1.02]
    assert round(discrete['curvature']['error_reduction']*100)==-6
    for key,expected in {'event_common':[(159,165),(196,200)],'event_rare':[(4,100),(160,186)],
                         'count_rare':[(125,145),(187,196)],'binary_rare':[(96,114),(166,175)]}.items():
        reports=[cases[key]['fits'][k]['observed']['coverage']['OMEGA'] for k in ('laplace','quadrature')]
        assert [(r['covered'],r['of']) for r in reports]==expected
    cells=read('optimizer_capabilities/reports/matrix.json')['cells']
    assert len(cells)==37 and all(len(r)==22 for r in cells.values())
    assert sum(v=='runs' for r in cells.values() for v in r.values())==776
    study=read('gp_flow_geometry/reports/study.json')['decision']
    assert study['decision']=='no_go' and not study['checks']['numerics']['met']
    assert study['checks']['identifiability']['value']['sparse']==.44
    gain=study['checks']['predictive_gain']['value']
    assert gain['n']==200 and [round(x,3) for x in [gain['mean'],*gain['interval']]]==[-.025,-.203,.122]
    coverage=read('causal_er/followups/reports/coverage_standard.json')
    assert coverage['configuration']=={'trials':100,'bootstrap':100}
    for method,level,pair in [('tmle_shift','up',[.96,.89]),('tmle_bin','1.0',[1,.87])]:
        arm=coverage['summary'][method]
        assert arm['succeeded']==arm['trials']==100
        assert [arm[k][level]['coverage'] for k in ('influence_curve','bootstrap')]==pair
    cases=read('pbpk/reports/pbpk_evidence.json')['cases']
    ddi=next(c for c in cases if c['case']=='ddi with inhibitor')
    assert round(ddi['ratios']['auc_ratio']['reference_continuous'],3)==6.457


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--refresh',action='store_true',help='Record the reviewed document revisions')
    args=p.parse_args()
    verify(args.source,args.refresh)
    import subprocess, sys
    import os
    from catalog import local_binary
    binary=local_binary(args.source)
    import language_atlas
    language_atlas.verify(binary,args.source)
    subprocess.run([sys.executable,ROOT/'examples/plots/check.py','--source',args.source,
                    *([] if binary else ['--offline'])],check=True,
                   env={**os.environ,**({'MANTRA_BIN':str(Path(binary).resolve()),
                        'PATH':str(Path(binary).resolve().parent)+os.pathsep+os.environ['PATH']} if binary else {})})
    subprocess.run([sys.executable,ROOT/'examples/shape/figures.py'],check=True)
    subprocess.run([sys.executable,ROOT/'examples/shape/occasion/figures.py'],check=True)
    subprocess.run([sys.executable,ROOT/'examples/shape/occasion/study.py','--source',args.source,
                    *([] if binary else ['--offline'])],
                   env={**os.environ,**({'MANTRA_BIN':binary} if binary else {})},check=True)
    if binary:
        subprocess.run([sys.executable,ROOT/'examples/shape/check.py','--source',args.source],
                       env={**os.environ,'MANTRA_BIN':binary},check=True)
        subprocess.run([sys.executable,ROOT/'examples/language/check.py'],
                       env={**os.environ,'MANTRA_BIN':binary},check=True)
    subprocess.run([sys.executable, 'examples/evidence/check.py', '--source', str(args.source)], check=True)
    import model_library
    import construction
    construction.verify(model_library.load(args.source)['entries'], args.source)
