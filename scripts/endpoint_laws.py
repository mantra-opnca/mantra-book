"""Typeset conditional observation laws from the library packages.

See docs/likelihood-library.md, docs/model-ir.md and the endpoint-specific
example READMEs. Refuse an unfamiliar binding rather than guessing a link.
"""
from html import escape as h


def formula(text):
    return '<div class="law-eq">'+text+'</div>'


def observation(e,law):
    def name(key):
        assert key in e['parameters'],(e['slug'],key)
        return '<code>'+h(key)+'</code>'

    def residual(binding):
        assert set(binding)=={'residual'}
        return name(binding['residual']['id'])

    def link(kind):
        return {'prediction':{'link':kind}}

    kind = law['kind']
    y,f = '<i>Y</i>','<i>F</i>'
    if kind in ('combined_normal','additive_normal','proportional_normal'):
        parts,keys = [],[]
        if kind!='proportional_normal':
            parts.append('<i>a</i>²')
            keys.append('<i>a</i> = '+name(law['sigma_add']))
        if kind!='additive_normal':
            parts.append('(<i>b</i> <i>F</i>)²')
            keys.append('<i>b</i> = '+name(law['sigma_prop']))
        assert len(law)==1+len(parts)
        label = {'combined_normal':'Combined normal','proportional_normal':'Proportional normal',
                 'additive_normal':'Additive normal'}[kind]
        return label,formula(f'{y} ∼ Normal({f}, '+ ' + '.join(parts)+')')+' · '.join(keys)
    if kind=='transform_both_sides':
        transform,error = law['transform'],law['error']
        assert transform['kind']=='box_cox' and error['kind']=='additive_normal'
        return 'Box–Cox transformation',(
            formula('g(<i>Y</i>) ∼ Normal(g(<i>F</i>), σ²)')+
            formula('g(<i>x</i>) = (<i>x</i><sup>λ</sup> − 1) / λ')+
            'λ = '+name(transform['lambda'])+' · σ = '+name(error['sigma_add'])+
            '<p>At λ = 0, g(<i>x</i>) = ln(<i>x</i>). The density on the observation scale includes the Jacobian.</p>')
    if kind=='distribution':
        family,p = law['family'],law['parameters']
        if family=='bernoulli':
            assert p=={'theta':link('logit')}
            return 'Bernoulli',formula('Pr(<i>Y</i> = 1) = expit(<i>F</i>)')
        if family=='ordered_logistic':
            assert p['eta']==link('identity') and set(p)=={'eta','c1','d2','d3'}
            return 'Ordered logistic',(
                formula('Pr(<i>Y</i> ≤ <i>k</i>) = expit(<i>c</i><sub>k</sub> − <i>F</i>)')+
                'c₁ = '+residual(p['c1'])+' · c₂ = c₁ + '+residual(p['d2'])+' · c₃ = c₂ + '+residual(p['d3']))
        if family=='neg_binomial_2':
            assert p['mu']==link('identity')
            return 'Negative binomial',(
                formula('E(<i>Y</i>) = <i>F</i> &emsp; Var(<i>Y</i>) = <i>F</i> + <i>F</i>² / ϕ')+
                'Dispersion ϕ = '+residual(p['phi']))
        if family=='weibull_ph':
            assert p['lambda']==link('log')
            return 'Weibull proportional hazards',(
                formula('λ = exp(<i>F</i>) &emsp; <i>S</i>(<i>t</i>) = exp(−λ<i>t</i><sup>k</sup>)')+
                'Shape <i>k</i> = '+residual(p['k']))
    if kind=='time_to_event':
        assert set(law)=={'kind','end_of_follow_up'}
        return 'Time to event',(
            formula('<i>h</i>(<i>t</i>) = <i>F</i>(<i>t</i>)')+
            formula('<i>S</i>(<i>t</i>) = exp(−∫₀<sup>t</sup> <i>h</i>(<i>u</i>) d<i>u</i>)')+
            'End of follow-up · <code>'+h(law['end_of_follow_up'])+'</code>')
    if kind=='mixed_likelihood':
        base,atom = law['components']
        assert atom['kind']=='point_mass' and set(base)=={'family','kind','parameters'}
        mixing = formula('<i>w</i> = expit('+residual(atom['weight'])+')')
        if base['family']=='bernoulli':
            assert atom['value']==1 and base['parameters']=={'theta':link('logit')}
            return 'Bernoulli with guessing',(
                formula('Pr(<i>Y</i> = 1) = <i>w</i> + (1 − <i>w</i>) expit(<i>F</i>)')+mixing)
        if base['family']=='poisson':
            assert atom['value']==0 and base['parameters']=={'lambda':link('identity')}
            return 'Zero-inflated Poisson',(
                formula('Pr(<i>Y</i> = 0) = <i>w</i> + (1 − <i>w</i>) exp(−<i>F</i>)')+mixing+
                'The Poisson component has mean <i>F</i> and weight 1 − <i>w</i>.')
    if kind in ('hidden_markov_likelihood','hidden_markov_member'):
        lines = []
        for state in law.get('states',law.get('emissions')):
            label = state.get('id',state.get('state'))
            emission = state['emission']
            assert emission['family']=='normal' and emission['kind']=='distribution'
            p = emission['parameters']
            mu = f
            if p['mu']!=link('identity'):
                shifted = p['mu']['shifted']
                assert shifted['link']=='identity'
                if shifted['shift']!={'constant':{'value':0.0}}:
                    mu += ' + '+residual(shifted['shift'])
            lines.append(formula(h(label.capitalize())+' &ensp; '+y+' ∼ Normal('+mu+', '+residual(p['sigma'])+'²)'))
        if 'chain' in law:
            chain, = [c for c in e['view']['chains'] if c['id']==law['chain']]
            corr, = chain['correlations']
            assert set(corr['members'])==set(e['endpoints'])
            lines.append('Within-visit correlation of '+h(' and '.join(corr['members']))+' · '+
                         ' · '.join(h(s['state'])+' '+residual(s['rho']) for s in corr['states']))
        return 'Normal by hidden state',''.join(lines)
    raise ValueError((e['slug'],law))


def endpoint_panel(e):
    slug = e['slug']
    view = e['view']
    m = view['map']
    nodes = {n['id']:n for n in m['nodes']}
    parts = [f'<details class="lib-laws" id="errors-{slug}"><summary>Endpoint and error models'
             f'<small>{h(e["title"])}</small></summary>',
             '<p><i>F</i> denotes the individual prediction for each endpoint.']
    if any(l['kind'] in ('combined_normal','proportional_normal','additive_normal','transform_both_sides',
                         'hidden_markov_likelihood','hidden_markov_member') for l in view['laws'].values()):
        parts.append(' The second argument of Normal is the variance.')
    if any(l['kind']=='mixed_likelihood' or l.get('family') in ('ordered_logistic','bernoulli')
           for l in view['laws'].values()):
        parts.append(' The inverse logit is expit(<i>x</i>) = 1 / (1 + exp(−<i>x</i>)).')
    parts.append('</p>')
    for endpoint,law in view['laws'].items():
        edge, = [r for r in m['relations'] if r['kind']=='observe' and r['target']=='endpoint:'+endpoint]
        source = nodes[edge['source']]
        label = source['label']
        if source['role']=='readout':
            equations = source.get('details',[])+[r['equation'] for r in m['relations']
                        if r['target']==source['id'] and 'equation' in r]
            eq, = set(equations)
            assert eq.startswith(label+' = '),eq
            label = eq
        title,body = observation(e,law)
        unit = e['endpoints'][endpoint][1]
        units = ' · '+h(unit) if unit and unit!='1' else ''
        parts.append(f'<div class="lib-law" data-endpoint="{h(endpoint)}">'
                     f'<strong>{h(endpoint)}</strong>{units} · {h(title)}'
                     f'<div class="law-prediction"><i>F</i> = <code>{h(label)}</code></div>'
                     f'{body}</div>')
    parts.append(f'<a href="#parameters-{slug}">Parameter table</a> · '
                 f'<a href="#view-{slug}">Model view</a></details>')
    return ''.join(parts)
