"""Publish checked credits by method. Keep verification extracts in the MANTRA checkout."""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT/'reference/methods.json'
INDEX = 'notation'
TOPICS = {
    'Structural models and observations':
        'matrix-exponential transit-absorption censored-likelihood composite-score competing-cause-specific structural-identifiability',
    'Numerical integration and differentiation':
        'bdf tsit45 esdirk34 rodas4 vern7-jet factored-joint-pass tsit45-jet sparse-lu contracted-adjoint',
    'Population likelihood and estimation':
        'marginal-integral agq-nodes expected-curvature first-order-gaussian-continuous '
        'laplace-adequacy iterative-two-stage classify compose-stage aggregate-moments',
    'Local optimization':
        'natural-gradient fisher bfgs lbfgs rbfgs rtr full-fisher-rao-trust-region '
        'damped-newton fisher-scoring trust-region coleman-li-trust-region armijo-line-search saddle-audit',
    'Global searches and sampling sequences':
        'gage cma-es multistart ess scrambled-sobol sobol-indices gp-surrogate-screen',
    'Uncertainty and Monte Carlo estimation':
        'd-ofv sir saem complete-data-louis importance-sampling importance-em',
    'Model evaluation':
        'geometric-distance randomized-quantile-residuals decode minimum-distance-curve shrinkage npde vpc pcvpc reference-corrected-vpc kernel-quantile binless-quantile-regression '
        'categorical-vpc event-process-vpc kernel-proportion penalized-multinomial-logit sample-quantiles derived-metric-comparison nca-check',
    'Covariate models and selection':
        'cossac samba covsamba scm scm-plus full-model frem restricted-cubic-spline group-lasso '
        'postre-lasso aalasso alasso stlsq',
    'Model comparison and prediction':
        'held-out-density vuong bic discriminate-mapped discriminate-parametric projpred postre-decide',
    'Bayesian inference':
        'population-prior regularized-horseshoe bayesian-group-lasso nuts metropolis-gibbs '
        'chain-diagnostics posterior-predictive abc-smc',
    'Nonparametric, variational and neural models':
        'npag imm variational glorot-uniform glorot-normal programmed-network',
    'Systems pharmacology':
        'deterministic-mechanistic-likelihood qsp-virtual-population gradient-activity mbam spatial-refinement',
    'Design, causal inference and bioequivalence':
        'first-order-fisher-rao robust-cvar causal-er longitudinal-aipw longitudinal-tmle pareto-epsilon-constraint mie-be aic-model-averaging bootstrap-model-selection',
}
ROLES = {
    'origin':'General method',
    'variant_implemented':'Formulation',
    'advocacy':'Tutorial or evaluation',
    'pharmacometric_introduction':'Pharmacometric application',
    'software_precedent':'Software precedent',
}


def project(source):
    refs = source/'docs/references'
    methods = json.loads((refs/'methods.json').read_text())['methods']
    bibliography = {work['key']:work for work in
                    json.loads((refs/'bibliography.json').read_text())['entries']}
    commands = json.loads((ROOT/'reference/catalog.json').read_text())['commands']
    works, entries = {}, {}
    for method in methods:
        credits = {}
        for c in method['credits']:
            work = bibliography[c['key']]
            if c['status'] != 'verified' or work['verification']['status'] != 'verified':
                continue
            assert c['locator'] and c['quote'] and c['claim']
            key = c['key']
            url = ('https://doi.org/'+work['doi']) if work.get('doi') else work['url']
            works[key] = dict(authors=[a['family'] for a in work['authors']],
                              year=work.get('year'), title=work['title'], url=url)
            roles = credits.setdefault(key, [])
            if c['role'] not in roles:
                roles.append(c['role'])
        if credits:
            bound = set()
            for surface in method['surfaces']:
                name=surface['command']
                if name=='*':
                    flag=surface['flag'].removeprefix('--')
                    bound.update(cmd for cmd,meta in commands.items()
                                 if any(a.get('long')==flag and
                                        (surface['value'] in a.get('possible_values',[]) or
                                         (cmd=='global' and flag=='generic-ode-linear-solver'
                                          and surface['value'] in ('sparse','auto')))
                                        for a in meta['arguments']))
                else:
                    bound.add('global' if name=='mantra' else name)
            assert bound and bound<=commands.keys(),(method['method'],bound)
            title = method['title']
            if method['method']=='derived-metric-comparison':
                title = 'Comparing derived metrics with simulations'
            entries[method['method']] = dict(title=title, commands=sorted(bound), credits=credits)
    return dict(methods=entries, works=works)


def validate(data):
    ids = ' '.join(TOPICS.values()).split()
    missing = set(data['methods']).symmetric_difference(ids)
    if missing or len(ids)!=len(set(ids)):
        raise ValueError(f'Check method index topics for unassigned, removed or repeated methods: {missing}')
    used = set()
    for method in data['methods'].values():
        assert method['credits']
        for key, roles in method['credits'].items():
            assert roles and set(roles)<=ROLES.keys()
            used.add(key)
            work = data['works'][key]
            assert work['authors'] and work['title'] and work['url'].startswith('https://'),key
    assert used==data['works'].keys()


def load():
    data = json.loads(FILE.read_text())
    validate(data)
    return data


def author(work):
    names = [n.title() if n.isupper() and len(n)>4 else n for n in work['authors']]
    label = ' and '.join(names) if len(names)<=2 else names[0]+' et al.'
    return label + (f" ({work['year']})" if work['year'] else '')


def target(url):
    return quote(url, safe=":/#?&=%+.,~_-")


def method_links(data, command):
    for method,entry in data['methods'].items():
        if command in entry['commands']:
            yield f'{INDEX}.html#method-{method}',entry['title']


def search_text(data,entry):
    fields=[entry['title']]
    for key in entry['credits']:
        w=data['works'][key]
        fields.extend([', '.join(w['authors']),str(w['year'] or ''),w['title']])
    return ' '.join(fields)


def markdown(data):
    lines = []
    for topic, group in TOPICS.items():
        lines.append('### '+topic+' {#sources-'+group.split()[0]+'}')
        for method in group.split():
            entry=data['methods'][method]
            heading = 'Scripted replay of programmed networks' if method=='programmed-network' else entry['title']
            lines.append(f"#### {heading} {{#method-{method} .unnumbered .unlisted}}")
            citations=[]
            for key,roles in entry['credits'].items():
                w=data['works'][key]
                title=w['title'].rstrip('.')
                title=re.sub(r'([\\\[\]*_])', r'\\\1',title)
                role=', '.join(ROLES[r] for r in roles)
                citations.append(f"- {author(w)}. [{title}]({target(w['url'])}). *{role}*")
            lines.append('\n'.join(citations))
    return '\n\n'+'\n\n'.join(lines)+'\n'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--refresh',action='store_true')
    args=parser.parse_args()
    if args.refresh and not args.source:
        parser.error('Refreshing requires --source')
    if args.source:
        expected=project(args.source)
        validate(expected)
        if args.refresh:
            FILE.write_text(json.dumps(expected,indent=2,ensure_ascii=False)+'\n')
        if expected!=load():
            raise SystemExit('MANTRA credits changed. Review and refresh the method index.')
    data=load()
    print(f"Checked {len(data['methods'])} methods and {len(data['works'])} works.")
