"""Account for MANTRA guides by chapter. A route is an editorial assignment, not proof of completeness."""
import json
import hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
# Each document has a primary home. Other chapters can use it as well.
ROUTES = {
    'introduction': 'architecture',
    'study-data': 'adppk-import data-binding reset-steady-state-conventions unit-definitions',
    'structural-models': 'model-ir model-authoring model-events model-map',
    'random-effects': 'covariate-trajectories',
    'observation-models': 'likelihood-library log-space-predictions',
    'simulation': 'derived-metrics output-traces virtual-population-events',
    'marginal-likelihood': 'agq lower-laplace objective-decomposition',
    'optimization': 'benchmark-fit conventional-trust-region global-start',
    'staged-estimation': 'first-order-recovery fit-pipeline iterative-two-stage segmented-iov',
    'convergence': 'saddle-audit',
    'identifiability': 'curvature-geodesics identifiability structural-identifiability surface-exploration',

    'diagnostics': 'nca-check vpc',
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
    'figures': 'mmf plotting',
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
    'implementation and contribution conventions': 'agent-context/repo-map code-harmonization-g3 extending-optimizers extending-parameter-blocks',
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
    cells=read('optimizer_capabilities/reports/matrix.json')['cells']
    assert len(cells)==29 and all(len(r)==22 for r in cells.values())
    assert sum(v=='runs' for r in cells.values() for v in r.values())==493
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
