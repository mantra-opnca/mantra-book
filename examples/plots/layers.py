"""Author layers from observed data, or edit a theme by role. Run inside the exercise."""
from pathlib import Path
from copy import deepcopy
import hashlib
import json
import math
import sys

def write(name, value):
    with Path(name).open("x") as stream:
        json.dump(value,stream,indent=2,allow_nan=False)
        stream.write("\n")

def read(name):
    return json.loads(Path(name).read_text())

def credit(name):
    return {"name":"mantra-book/"+name,"version":"1"}

def mark_predictions():
    spec=read('observations.spec.json')
    line=next(layer for layer in spec['layers'] if layer['role']=='predicted')
    marks=deepcopy(line)
    marks.update(id="fitted-points",name="individual at visits",geom={"kind":"point"})
    spec['layers'].insert(0,marks)
    spec['title']='P01 at the six collection times'
    spec['provenance']['builder']=credit('mark-predictions')
    write("markers.spec.json",spec)

def theme():
    style=read("light.json")
    for role in style['roles']:
        if role['role']=='predicted':
            role.update(shape='square',dash='dashed')
        if role['role']=='population_predicted':
            role.update(dash='solid')
    write('symbols.json',{'roles':style['roles']})

def peaks():
    path=Path('oral/events.json')
    records=read(path)['records']
    maxima={}
    for row in records:
        if row['kind']=='observation':
            sid=row['subject']
            maxima[sid]=max(row['value'], maxima.get(sid,-math.inf))
    values=sorted(maxima.values())
    n=len(values)
    assert n==30
    def draw(name,title,ylabel,x,y,geom,stat):
        columns=[{'name':key,'values':{'kind':'number','data':data}} for key,data in [('x',x),('y',y)]]
        write(name+'.spec.json', {
            'schema_version':'mantra.plot-spec/v1alpha2', 'title':title, 'analysis':name,
            'tables':[{'id':'peaks','columns':columns}],
            'layers':[{'id':'summary','table':'peaks','name':ylabel,'role':'distribution',
                       'geom':geom,'mapping':{'x':'x','y':'y'},'stat':stat}],
            'x':{'kind':'continuous','label':'Largest measured concentration','unit':'mg/L'},
            'y':{'kind':'continuous','label':ylabel},
            'notes':['One maximum per participant over six visits (n = 30).'],
            'provenance':{'builder':credit(name),'sources':[
                {'kind':'events','digest':'sha256:'+hashlib.sha256(path.read_bytes()).hexdigest()}]}})
    x=sorted(set(values))
    y=[sum(v<=cut for v in values)/n for cut in x]
    draw('steps','Distribution of sampled peaks','Cumulative proportion',
         [x[0]]+x,[0]+y,{'kind':'step','direction':'hv'},
         {'transform':'ecdf','algorithm':'proportion at or below each distinct maximum',
          'parameters':{'n':n,'non_finite':0}})
    h=0.08
    grid=[min(values)-4*h+i*(max(values)-min(values)+8*h)/180 for i in range(181)]
    density=[sum(math.exp(-0.5*((t-v)/h)**2) for v in values)/(n*h*math.sqrt(2*math.pi)) for t in grid]
    draw('area','Sampled peaks with a Gaussian kernel','Density (L/mg)',
         grid,density,{'kind':'area','baseline':0},
         {'transform':'density','algorithm':'Gaussian kernels at the participant maxima',
          'parameters':{'n':n,'bandwidth':h,'unit':'mg/L'}})

if __name__=='__main__':
    {'peaks':peaks,'markers':mark_predictions,'symbols':theme}[sys.argv[1]]()
