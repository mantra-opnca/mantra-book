"""Build alternative planning requests for the three-visit oral study."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'applications'))
from design import design

def planning():
    worlds=dict(source="scenarios",scenarios=[
        dict(id=name,weight=w,parameters={"KA":ka})
        for name,w,ka in [('slow',.2,.5),('central',.6,1.),('fast',.2,2.)]])
    for name,choice in [
        ('local',dict(kind='local')),
        ('average',dict(kind='bayesian',worlds=worlds,formulation='expected_utility')),
        ('pooled',dict(kind='bayesian',worlds=worlds,formulation='criterion_of_expected_information')),
        ('minimum',dict(kind='robust',worlds=worlds,
                        rule=dict(rule='minimax_efficiency',references=dict(kind='computed')),
                        surrogate=dict(kind='soft_minimum',temperature=.001))),
        ('tail',dict(kind='robust',worlds=worlds,rule=dict(rule='cvar',alpha=.25),
                     surrogate=dict(kind='smoothed_tail',temperature=.001)))]:
        events,request=design()
        del request['simulation_estimation']
        request['uncertainty']=choice
        yield name,events,request

if __name__=='__main__':
    d=Path(sys.argv[1])
    d.mkdir(parents=True,exist_ok=False)
    for name,events,request in planning():
        (d/(name+'.json')).write_text(json.dumps(request,indent=2)+'\n')
    (d/'three.json').write_text(json.dumps(events,indent=2)+'\n')
