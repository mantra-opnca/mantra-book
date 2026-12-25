"""Change only the reporting format of study S0 or the pairing within one arm."""
from copy import deepcopy
from math import exp, log
from statistics import mean, variance


def summaries(events, population):
    data, pop = deepcopy(events), deepcopy(population)
    rows = data['records']
    data['records'] = [r for r in rows if r['subject'].startswith('S1')]
    for j in range(3):
        arm = f'S0A{j}'
        subset = [r for r in rows if r['subject'].startswith(arm)]
        weights = [log(r['value']) for r in subset if r.get('covariate') == 'WT']
        responses = [r['value'] for r in subset if r['kind'] == 'observation']
        assert len(weights) == len(responses) == 8
        desc = deepcopy(population['arms'][j])
        desc['subject'] = arm
        desc['law'].update(mean=[mean(weights)], covariance=[[variance(weights)]])
        pop['arms'].append(desc)
        for r in deepcopy(subset[:6]):
            r['subject'] = arm
            if r.get('covariate') == 'WT':
                r['value'] = exp(mean(weights))
            if r['kind'] == 'observation':
                r.update(kind='aggregate_observation', statistics={'n':len(responses)}, value=mean(responses))
            data['records'].append(r)
    data['records'].sort(key=lambda r:r['source_row'])
    return data, pop


def exchange(events):
    data = deepcopy(events)
    a, b = [r for r in data['records'] if r['kind']=='observation'
            and r['subject'] in ('S0A1I1', 'S0A1I4')]
    a['value'], b['value'] = b['value'], a['value']
    return data
