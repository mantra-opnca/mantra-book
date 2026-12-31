"""Run the editorial check and verify that refreshes cannot silently bless omissions."""
from copy import deepcopy
import coverage as audit


def mutations():
    data=audit.read('reference/catalog.json')
    def inventory(catalog):
        return set(audit.inventory(catalog,{str(i):'' for i in range(len(audit.read('contents.json')))},[],{},{}))
    sample={'commands':{'fit':deepcopy(data['commands']['fit'])},'documents':{}}
    before=inventory(sample)
    arg=next(a for a in sample['commands']['fit']['arguments'] if a['id']=='optimizer')
    arg['possible_values'].append('uncovered-method')
    added=inventory(sample)-before
    assert any(v.startswith('option\toptimizer\t') for v in added)
    assert any(v.startswith('command\tfit\t') for v in added)
    sample['commands']['unassigned-command']=sample['commands']['fit']
    try:
        inventory(sample)
    except SystemExit as exc:
        assert 'unassigned-command' in str(exc)
    else:
        raise AssertionError('New command had no editorial assignment')
    lesson=[('analysis','exercise','mantra example|median')]
    body='### Calculation {#sec-exercise}\n`mantra example` gives the median.\n'
    assert not audit.audit({'analysis':body},lesson)
    for text in ('',body.replace('median','mean'),body.replace('median','[here](median)'),
                 body.replace('median','<!--median-->'),body.replace('median','\n### Different section\nmedian')):
        assert audit.audit({'analysis':text,'commands':body},lesson)


if __name__=='__main__':
    audit.check()
    mutations()
