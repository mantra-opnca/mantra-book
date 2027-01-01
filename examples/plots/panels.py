"""Write a two-fit plotset in the prepared project exercise."""
import json
from pathlib import Path

def attempt(stem):
    record=json.loads(Path('lesson',stem+'.json').read_text())
    return {'kind':'attempt','attempt':record['attempt_id']}

spec={
    'schema_version':'mantra.plotset/v1alpha1','name':'starting-values',
    'theme':{'base':'journal'},'size':{'width':860,'height':540,'dpi':150},
    'formats':['svg','png'],
    'sources':{'first':attempt('fit'),'other':attempt('second')},
    'plots':[
        {'name':'visits','builder':'observations',
         'arguments':[{'source':'first'},'--diagnostics',{'source':'first'},'--subject','P01']},
        {'name':'estimates','builder':'forest','theme_base':'print',
         'arguments':[{'source':'first'},{'source':'other'},'--level','0.95']},
    ]}
with open('pair.json','x') as out:
    json.dump(spec,out,indent=2)
