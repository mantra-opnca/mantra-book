"""Write synthetic histories for the event-process examples."""
import json
from pathlib import Path

def save(name, value):
    with Path(name+'.json').open('x') as f:
        json.dump(value, f, indent=2)

def study(name):
    marker = {'entry':'ENTRY', 'assessed':'VISIT'}.get(name)
    data = dict(schema_version='mantra.events/v1alpha5',
                units=dict(time='h', amount='mg', concentration='mg/L'),
                covariates=[dict(id='FU',value=dict(type='numeric',unit='h'),
                                 missingness=dict(policy='forbidden'))], records=[])
    if marker:
        data['series'] = [dict(id=marker, value=dict(type='marker'),
                               missingness=dict(policy='forbidden'))]
    if name == 'causes':
        data['record_values'] = [dict(id='CAUSE',value=dict(type='numeric',unit='1'),
            missingness=dict(policy='explicit_states',states=['event_free']))]
    rows = data['records']
    def add(t, order, kind, **fields):
        rows.append(dict(subject=subject,source_row=len(rows),time=t,order=order,kind=kind,**fields))
    for i, time in enumerate([6,10,14,None]):
        subject = f"P{i+1}"
        add(0,None,'covariate_value',covariate='FU',value=20)
        if name == 'entry':
            add([0,4,8,8][i],1,'series_event',series=marker)
        if name == 'assessed':
            for t in [4,8,12,16,20]:
                add(t,1,'series_event',series=marker)
                if time and t>time:
                    add(t,2,'censored_observation',endpoint='EVENT',
                        direction='interval',lloq=t-4,uloq=t)
                    break
            if time:
                continue
        fields = {}
        if name == 'causes':
            fields['record_values'] = dict(CAUSE=[1,2,1,{'missing':'event_free'}][i])
        if name == 'recurrent':
            for t in [[6,10],[10],[14,18],[]][i]:
                add(t,2,'observation',endpoint='EVENT',value=t)
        elif time and name != 'assessed':
            add(time,2,'observation',endpoint='EVENT',value=time,**fields)
            continue
        add(20,2,'censored_observation',endpoint='EVENT',direction='right',uloq=20,**fields)
    return data

if __name__=='__main__':
    for name in ('entry','assessed','causes','recurrent'):
        save(name+'.events',study(name))
    save('request',dict(schema_version='mantra.event-process-vpc-request/v1alpha1',
                        times=[4,6,8,10,12,14,16,18],quantile_type='type7',interval=0.9,
                        design_assumptions='Fixed entries, visits and end of follow-up',
                        failure_policy='refuse'))
